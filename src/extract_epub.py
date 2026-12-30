"""Extrai capítulos e parágrafos de um EPUB com capítulos identificáveis."""

from __future__ import annotations

import posixpath
import zipfile
from pathlib import Path
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree

from extract import CHAPTER_RE, build_paragraphs
from schemas import ExtractionReport, Paragraph


def _local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _text(element: ElementTree.Element) -> str:
    return " ".join("".join(element.itertext()).split())


def extract_epub(
    epub_path: Path,
    work_id: str,
    work_title: str,
) -> tuple[list[Paragraph], ExtractionReport]:
    """Lê os documentos XHTML na ordem do spine e usa cabeçalhos de capítulo."""
    with zipfile.ZipFile(epub_path) as archive:
        names = set(archive.namelist())
        container = ElementTree.fromstring(archive.read("META-INF/container.xml"))
        rootfile = next(
            (
                element.attrib["full-path"]
                for element in container.iter()
                if _local_name(element.tag) == "rootfile"
                and element.attrib.get("full-path")
            ),
            None,
        )
        if rootfile is None:
            raise ValueError(f"OPF não encontrado no EPUB: {epub_path.name}")

        package = ElementTree.fromstring(archive.read(rootfile))
        manifest = {
            item.attrib["id"]: item
            for item in package.iter()
            if _local_name(item.tag) == "item" and item.attrib.get("id")
        }
        spine = next(
            (
                element
                for element in package.iter()
                if _local_name(element.tag) == "spine"
            ),
            None,
        )
        if spine is None:
            raise ValueError(f"spine não encontrado no EPUB: {epub_path.name}")

        pages: list[list[str]] = []
        base = posixpath.dirname(rootfile)
        for itemref in spine:
            item = manifest.get(itemref.attrib.get("idref", ""))
            if item is None or item.attrib.get("media-type") != "application/xhtml+xml":
                continue
            href = urlsplit(item.attrib["href"])
            if href.scheme or href.netloc:
                continue
            document_path = posixpath.normpath(
                posixpath.join(base, unquote(href.path))
            )
            if document_path not in names:
                raise ValueError(
                    f"documento do EPUB não encontrado: {document_path}"
                )

            document = ElementTree.fromstring(archive.read(document_path))
            body = next(
                (
                    element
                    for element in document.iter()
                    if _local_name(element.tag) == "body"
                ),
                None,
            )
            if body is None:
                continue

            heading = next(
                (
                    text
                    for element in body.iter()
                    if _local_name(element.tag)
                    in {"h1", "h2", "h3", "h4", "h5", "h6"}
                    and CHAPTER_RE.match(text := _text(element))
                ),
                None,
            )
            if heading is None:
                continue

            page = [heading]
            page.extend(
                text
                for element in body.iter()
                if _local_name(element.tag) == "p" and (text := _text(element))
            )
            pages.append(page)

    return build_paragraphs(pages, work_id=work_id, work_title=work_title)
