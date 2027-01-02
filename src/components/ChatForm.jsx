import { useState } from 'react';
import { SearchModeSelector } from './SearchModeSelector';

export const ChatForm = () => {
  const [userInput, setUserInput] = useState('');
  const [searchMode, setSearchMode] = useState('multi'); // padrão: multi-obra
  const [selectedWork, setSelectedWork] = useState(null); // null = todas obras

  // Quando o modo muda, reseta a seleção de obra se for multi
  const handleModeChange = (mode) => {
    setSearchMode(mode);
    if (mode === 'multi') {
      setSelectedWork(null);
    }
  };

  // Atualiza a obra selecionada (só usado quando mode = mono)
  const handleWorkSelect = (works) => {
    // works é array, pegamos o primeiro se houver
    setSelectedWork(works.length > 0 ? works[0] : null);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!userInput.trim()) return;

    const payload = {
      question: userInput.trim(),
      mode: searchMode,
      // Envia work apenas se modo mono e obra selecionada
      work: searchMode === 'mono' && selectedWork ? selectedWork : null,
    };

    try {
      const response = await fetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });

      const data = await response.json();
      // Aqui poderíamos mostrar a resposta no próprio formulário
      // ou navegar para outro componente
      console.log('Resposta do chat:', data);
    } catch (error) {
      console.error('Erro ao enviar pergunta:', error);
    }

    setUserInput('');
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-4 max-w-2xl bg-white rounded-lg p-6 shadow-sm">
      {/* Selector de modo e obras - ocupa toda a largura */}
      <SearchModeSelector
        onModeChange={handleModeChange}
        onWorkSelect={handleWorkSelect}
        currentMode={searchMode}
        selectedWorks={[selectedWork] || null}
      />

      <div>
        <textarea
          value={userInput}
          onChange={(e) => setUserInput(e.target.value)}
          placeholder="Digite sua pergunta sobre Machado de Assis..."
          rows={2}
          className="w-full border rounded-md px-3 py-2 focus:outline-none focus:ring-2 focus:ring-primary focus:ring-offset-2 resize-none"
        />
      </div>

      <button
        type="submit"
        className="group inline-flex items-center rounded-md px-4 py-2 text-sm font-medium text-white bg-primary hover:bg-primary/90 focus:outline-none focus:ring-2 focus:ring-primary focus:ring-offset-2 disabled:opacity-50 disabled:pointer-events-none transition-colors"
      >
        <span className="flex items-center gap-2">
          Enviar pergunta
          <svg className="w-4 h-4" fill="none" stroke="currentColor">
            <path d="M12 5v.01M12 12v.01M12 19v.01M5 12h.01M12 12l2.29-2.29a1 1 0 011.41 0l1.76 1.76a1 1 0 01-1.42 1.41L16.73 15H2v-2h14.73l-1.15-1.15a1 1 0 010-1.42l1.76-1.76a1 1 0 011.41 0l1.76 1.76L12 5z" stroke="currentColor" strokeWidth="none" fill="currentColor"/>
          </svg>
        </span>
      </button>
    </form>
  );
};