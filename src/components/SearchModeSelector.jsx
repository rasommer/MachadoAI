import { useState, useEffect } from 'react';

/**
 * SearchModeSelector - Componente para seleção de modo de busca (mono vs multi-obra)
 * 
 * Props:
 * - onModeChange: (mode: 'mono' | 'multi') => void
 * - onWorkSelect: (works: string[]) => void
 * - currentMode: 'mono' | 'multi' (padrão: 'multi')
 * 
 * Estado interno:
 * - works: lista dinâmica de obras buscada do backend (/api/works)
 * - selected: códigos das obras selecionadas (ex: ['DC'], ['QB', 'MPBC'])
 * - loadingWorks: indica se ainda está buscando a lista
 * - errorWorks: mensagem de erro se a busca falhar
 */

export const SearchModeSelector = ({
  onModeChange,
  onWorkSelect,
  currentMode = 'multi',
}) => {
  const [mode, setMode] = useState(currentMode);
  const [works, setWorks] = useState([]);
  const [selected, setSelected] = useState([]);
  const [loadingWorks, setLoadingWorks] = useState(true);
  const [errorWorks, setErrorWorks] = useState('');

  // Buscar lista de obras do backend ao montar o componente
  useEffect(() => {
    // pequeno delay para garantir que o backend já esteja up
    const timer = setTimeout(() => {
      fetch('/api/works')
        .then((res) => {
          if (res.status === 404) throw new Error('Endpoint /api/works não encontrado');
          if (!res.ok) throw new Error('HTTP ' + res.status);
          return res.json();
        })
        .then((data) => {
          console.log('✅ Obras carregadas do backend:', data);
          setWorks(data);
          
          // Mapear nomes para códigos do MachadoAI
          const codigoMap = {
            'Dom Casmurro': 'DC',
            'Quincas Borba': 'QB', 
            'Memórias Póstumas de Brás Cubas': 'MPBC',
          };
          
          // Converter nomes para códigos e selecionar todas as obras
          const codigos = data.map((w) => codigoMap[w] || w);
          setSelected(codigos);
          setLoadingWorks(false);
        })
        .catch((err) => {
          console.error('❌ Erro ao carregar obras do backend:', err);
          // Mesmo com erro, usar obras padrão do MachadoAI para não bloquear a UI
          const defaultWorks = ['Dom Casmurro', 'Quincas Borba', 'Memórias Póstumas de Brás Cubas'];
          const defaultCodes = ['DC', 'QB', 'MPBC'];
          setWorks(defaultWorks);
          setSelected(defaultCodes);
          setErrorWorks(err.message);
          setLoadingWorks(false);
        });
    }, 1500); // 1.5 segundos delay para garantir que backend esteja rodando
    
    return () => clearTimeout(timer);
  }, [onWorkSelect]);

  // Helper para renderizar chip de obra
  const renderWorkChip = (code) => {
    const nomeMap = {
      'DC': 'Dom Casmurro',
      'QB': 'Quincas Borba', 
      'MPBC': 'Memórias Póstumas',
    };
    const label = nomeMap[code] || code;
    return (
      <span
        key={code}
        className="bg-primary/10 text-primary text-xs rounded-full px-2 py-0.5 inline-flex items-center"
      >
        {label}
        <button
          type="button"
          className="ml-1 text-xs text-gray-400 hover:text-gray-300"
          onClick={() => setSelected(prev => prev.filter(v => v !== code))}
        >
          ×
        </button>
      </span>
    );
  };

  // Se ainda estiver carregando, mostrar spinner/texto
  if (loadingWorks) {
    return (
      <div className="space-y-4 text-center">
        <p className="text-sm text-gray-500">Carregando obras do corpus...</p>
        <p className="text-xs text-gray-400">Isso pode levar alguns instantes na primeira vez</p>
      </div>
    );
  }

  // Se houve erro, mostrar mensagem mas continuar com obras padrão
  if (errorWorks && works.length === 0) {
    return (
      <div className="space-y-4 text-center">
        <p className="text-sm text-red-500">Erro ao carregar obras: {errorWorks}</p>
        <p className="text-xs text-gray-500">Usando obras padrão do MachadoAI</p>
        {/* Mesmo com erro, continuar com o componente funcional */}
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {/* === RADIO BUTTONS === */}
      <div className="grid grid-cols-2 gap-2">
        <label>
          <input
            type="radio"
            name="search-mode"
            value="mono"
            checked={mode === 'mono'}
            onChange={(e) => setMode(e.target.value)}
            className="radio-internal:ring-offset-2 ring-offset-gray-100 cursor-pointer"
          />
          <span className="text-sm font-medium text-gray-800">Mono-obra</span>
        </label>
        <label>
          <input
            type="radio"
            name="search-mode"
            value="multi"
            checked={mode === 'multi'}
            onChange={(e) => setMode(e.target.value)}
            className="radio-internal:ring-offset-2 ring-offset-gray-100 cursor-pointer"
          />
          <span className="text-sm font-medium text-gray-800">Multi-obra</span>
        </label>
      </div>

      {/* === CAMPO DINÂMICO BASEADO NO MODO === */}
      {mode === 'mono' ? (
        /** MONO-OBRA: Select para escolher uma obra */
        <div className="flex items-center gap-2">
          <select
            value={selected[0] || ''}
            onChange={(e) => setSelected([e.target.value])}
            onBlur={() => onWorkSelect(selected)}
            className="border rounded-md px-2 py-1 text-sm focus:outline-none focus:ring-2 focus:ring-primary focus:ring-offset-2"
          >
            <option value="">-- Selecionar obra --</option>
            {works.map((work) => (
              <option key={work} value={work}>
                {work}
              </option>
            ))}
          </select>
          
          {/* Chips de seleção (mono tem no máximo 1) */}
          {selected[0] && (
            <span 
              className="ml-2 bg-primary/10 text-primary text-xs rounded-full px-2 py-0.5"
            >
              {works.find(w => w === selected[0]) || selected[0]}
              <button
                type="button"
                className="ml-1 text-xs text-gray-400 hover:text-gray-300"
                onClick={() => setSelected([null])}
              >
                ✕
              </button>
            </span>
          )}
        </div>
      ) : /** MULTI-OBRA */ (
        /** MULTI-OBRA: Mostra chips das obras selecionadas */
        {selected.length > 0 ? (
          <div className="flex flex-wrap gap-2">
            {selected.map(renderWorkChip)}
          </div>
        ) : (
          <p className="text-sm text-gray-400 opacity-70">
            Nenhuma obra selecionada (busca em todas)
          </p>
        )}
      )}
    </div>
  );
};