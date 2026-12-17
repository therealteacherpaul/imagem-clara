import { DatabaseSync } from 'node:sqlite';

const contexts = [
  { id: 'atividade', label: 'A imagem é parte da atividade' },
  { id: 'apoio', label: 'A imagem complementa uma explicação' },
  { id: 'decorativa', label: 'A imagem só enfeita o material' }
];
const questions = [
  { id: 'incluir', label: 'O que incluir na descrição?' },
  { id: 'posicao', label: 'Preciso mencionar posição ou cor?' },
  { id: 'alt', label: 'Precisa de texto alternativo?' }
];
const tutorial = 'https://www.w3.org/WAI/tutorials/images/';
const informative = 'https://www.w3.org/WAI/tutorials/images/informative/';
const decorative = 'https://www.w3.org/WAI/tutorials/images/decorative/';
const rules = [
  ['ATV-01', 'atividade', 'incluir', 'Descreva o que o aluno precisa observar para realizar a atividade. Deixe de fora os detalhes que não ajudam a entender a instrução.', 'W3C WAI · Imagens informativas', informative],
  ['ATV-02', 'atividade', 'posicao', 'Se a atividade depende de comparar a posição ou a cor dos objetos, inclua essa informação. Exemplo: uma caneca vermelha à esquerda e uma azul à direita. Confira se essa relação realmente aparece na foto.', 'W3C WAI · Imagens informativas', informative],
  ['ATV-03', 'atividade', 'alt', 'Sim, quando a imagem transmite informação necessária para resolver a atividade. A descrição deve comunicar essa informação sem depender de olhar a foto.', 'W3C WAI · Tutorial de imagens', tutorial],
  ['APO-01', 'apoio', 'incluir', 'Destaque a informação que a imagem acrescenta à explicação. Se o texto ao lado já transmite exatamente a mesma informação, evite repetir todos os detalhes.', 'W3C WAI · Imagens informativas', informative],
  ['APO-03', 'apoio', 'alt', 'Depende do que a imagem acrescenta. Se traz informação que não está no texto, descreva o essencial. Se apenas repete integralmente a explicação, revise se ela precisa de uma descrição própria.', 'W3C WAI · Tutorial de imagens', tutorial],
  ['DEC-01', 'decorativa', 'incluir', 'Se a imagem só enfeita e não comunica conteúdo da atividade, não é necessário criar uma descrição para a versão final do material.', 'W3C WAI · Imagens decorativas', decorative],
  ['DEC-03', 'decorativa', 'alt', 'Para uma imagem realmente decorativa em HTML, use texto alternativo vazio (alt=""). Se ela transmite conteúdo, reavalie a classificação antes de deixar a descrição vazia.', 'W3C WAI · Imagens decorativas', decorative]
];

export function createGuidanceDb() {
  const db = new DatabaseSync(':memory:');
  db.exec(`CREATE TABLE guidance (id TEXT PRIMARY KEY, context TEXT NOT NULL, question TEXT NOT NULL,
    answer TEXT NOT NULL, source TEXT NOT NULL, url TEXT NOT NULL, UNIQUE(context, question));`);
  const insert = db.prepare('INSERT INTO guidance VALUES (?, ?, ?, ?, ?, ?)');
  for (const row of rules) insert.run(...row);
  const select = db.prepare('SELECT id, answer, source, url FROM guidance WHERE context = ? AND question = ?');
  return {
    options: { contexts, questions },
    lookup(context, question) {
      const selected = contexts.find(x => x.id === context);
      const prompt = questions.find(x => x.id === question);
      if (!selected || !prompt) return { valid: false };
      const row = select.get(context, question);
      return row
        ? { valid: true, found: true, id: row.id, answer: row.answer, source: { label: row.source, url: row.url }, context: selected.label, question: prompt.label }
        : { valid: true, found: false, answer: 'Não há orientação cadastrada para esta combinação. Escolha outra pergunta ou consulte a referência geral.',
            source: { label: 'W3C WAI · Tutorial de imagens', url: tutorial }, context: selected.label, question: prompt.label };
    },
    close() { db.close(); }
  };
}
