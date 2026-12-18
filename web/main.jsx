import brandIcon from './brand/virafrase-mark.svg';
import React, { useEffect, useRef, useState } from 'react';
import { createRoot } from 'react-dom/client';
import './style.css';
import { examples } from './examples.mjs';

async function request(path, init) {
  const response = await fetch(path, init);
  if (!response.ok) {
    const detail = await response.json().catch(() => ({}));
    throw new Error(detail.error || 'O serviço não respondeu. Tente novamente.');
  }
  return response;
}
const jsonPost = data => ({
  method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data),
});

function useObjectUrl(object) {
  const [url, setUrl] = useState('');
  useEffect(() => {
    if (!object) { setUrl(''); return; }
    const key = URL.createObjectURL(object);
    setUrl(key);
    return () => URL.revokeObjectURL(key);
  }, [object]);
  return url;
}

function PanelTitle({ number, title, subtitle }) {
  return <header className="panel-title"><span className="number" aria-hidden="true">{number}</span><div>
    <h2>{title}</h2><p>{subtitle}</p></div></header>;
}

const GUIDE_KEY = 'virafrase.guia-v1';

function QuickGuide({ dialog, onClose }) {
  return <dialog ref={dialog} className="quick-guide" aria-labelledby="guide-title" onClose={onClose}>
    <div className="guide-body">
      <p className="eyebrow">PRIMEIROS PASSOS</p>
      <h2 id="guide-title">Tua primeira descrição</h2>
      <ol className="steps">
        <li><strong>Escolhe uma imagem.</strong> Usa um exemplo pronto ou envia uma foto JPEG/PNG de até 8 MB.</li>
        <li><strong>Gera e confere o texto.</strong> O app descreve a imagem em inglês e traduz o rascunho para português. Corrige o que não bate com a foto.</li>
        <li><strong>Ouve ou baixa o áudio.</strong> Os dois áudios partem do texto revisado. Para o inglês, o app traduz esse texto antes de ler.</li>
      </ol>
      <p className="subtle">A IA pode inventar detalhes. A consulta de orientação é separada e depende do contexto que tu selecionares.</p>
      <form method="dialog" className="guide-actions">
        <button type="submit" autoFocus>Começar</button>
        <button type="submit" className="secondary">Pular guia</button>
      </form>
    </div>
  </dialog>;
}

function About() {
  return <section id="sobre" className="panel about" aria-labelledby="about-title">
    <h2 id="about-title">Sobre e como usar</h2>
    <p>O ViraFrase ajuda a preparar descrições para materiais didáticos. Ele gera um rascunho que tu podes revisar antes de usar em aula.</p>
    <div className="about-columns">
      <div>
        <h3>O que faz</h3>
        <ul>
          <li>Traz seis imagens prontas na biblioteca. Também podes usar uma foto tua na sessão, sem adicioná-la à biblioteca.</li>
          <li>Descreve em inglês, traduz para português e gera áudio em português ou em inglês a partir do texto revisado. A legenda original fica visível para comparação.</li>
          <li>Consulta orientações e fontes de acordo com o contexto da aula e a pergunta que tu escolheres.</li>
        </ul>
      </div>
      <div>
        <h3>O que não faz</h3>
        <ul>
          <li>Não garante que a descrição esteja certa: pode trocar cores, omitir coisas ou inventar detalhes.</li>
          <li>Não identifica a foto para buscar uma ficha. A consulta ao catálogo funciona independentemente da imagem.</li>
          <li>Não arquiva fotos enviadas, não aprende com elas e não certifica a acessibilidade do material.</li>
        </ul>
      </div>
    </div>
  </section>;
}

function App() {
  const dialog = useRef(null);
  const guideTrigger = useRef(null);
  const fileInput = useRef(null);
  const [activeExample, setActiveExample] = useState('');
  const [file, setFile] = useState(null);
  const preview = useObjectUrl(file);
  const [result, setResult] = useState(null);
  const [draft, setDraft] = useState('');
  const [spokenEnglish, setSpokenEnglish] = useState(null);
  const [audio, setAudio] = useState(null);
  const audioUrl = useObjectUrl(audio?.blob);
  const [stage, setStage] = useState('');
  const [photoError, setPhotoError] = useState('');
  const [options, setOptions] = useState(null);
  const [context, setContext] = useState('');
  const [question, setQuestion] = useState('');
  const [guidance, setGuidance] = useState(null);
  const [consulting, setConsulting] = useState(false);
  const [guideError, setGuideError] = useState('');

  useEffect(() => {
    let alive = true;
    request('/api/guidance/options').then(r => r.json()).then(data => {
      if (alive) setOptions(data);
    }).catch(err => { if (alive) setGuideError(err.message); });
    return () => { alive = false; };
  }, []);

  useEffect(() => {
    let seen = false;
    try { seen = localStorage.getItem(GUIDE_KEY) === '1'; } catch { /* storage may be unavailable */ }
    if (!seen && dialog.current && !dialog.current.open) dialog.current.showModal();
  }, []);

  function closeGuide() {
    try { localStorage.setItem(GUIDE_KEY, '1'); } catch { /* nothing else is persisted */ }
    guideTrigger.current?.focus();
  }

  function resetPhoto() {
    setResult(null); setDraft(''); setSpokenEnglish(null); setAudio(null); setFile(null); setPhotoError('');
    setActiveExample('');
  }

  async function chooseExample(example) {
    if (stage) return;
    resetPhoto();
    if (fileInput.current) fileInput.current.value = '';
    setStage('exemplo');
    try {
      const response = await request(example.url);
      const blob = await response.blob();
      setFile(new File([blob], example.file, { type: 'image/png' }));
      setActiveExample(example.file);
    } catch { setPhotoError('Não consegui abrir o exemplo. Tenta de novo ou envia uma foto tua.'); }
    finally { setStage(''); }
  }

  function selectFile(event) {
    const selected = event.target.files?.[0];
    if (!selected) return;
    resetPhoto();
    const type = selected.type || (/\.png$/i.test(selected.name) ? 'image/png' : /\.jpe?g$/i.test(selected.name) ? 'image/jpeg' : '');
    if (!['image/jpeg', 'image/png'].includes(type) || selected.size > 8 * 1024 * 1024) {
      setPhotoError('Escolha uma imagem JPEG ou PNG de até 8 MB.');
      event.target.value = '';
      return;
    }
    setFile(selected.type === type ? selected : new File([selected], selected.name, { type }));
  }

  async function describe() {
    if (!file || stage) return;
    setPhotoError(''); setResult(null); setDraft(''); setSpokenEnglish(null); setAudio(null); setStage('descrição');
    try {
      const response = await request('/api/describe', { method: 'POST', headers: { 'Content-Type': file.type }, body: file });
      const data = await response.json();
      setResult(data); setDraft(data.translated);
    } catch (err) { setPhotoError(err.message); }
    finally { setStage(''); }
  }

  async function synthesize(speechText, language) {
    const response = await request('/api/speak', jsonPost({ text: speechText, language }));
    setAudio({ language, blob: await response.blob() });
  }

  async function repeatReviewedEnglish() {
    if (!spokenEnglish?.trim() || stage) return;
    setPhotoError(''); setAudio(null); setStage('áudio');
    try { await synthesize(spokenEnglish.trim(), 'en-US'); }
    catch (err) { setPhotoError(err.message); }
    finally { setStage(''); }
  }

  async function speak(language) {
    const revised = draft.trim();
    if (!revised || stage) return;
    setPhotoError(''); setAudio(null);
    setStage(language === 'en-US' ? 'tradução do áudio' : 'áudio');
    try {
      let speechText = revised;
      if (language === 'en-US') {
        const response = await request('/api/translate-to-english', jsonPost({ text: revised }));
        const { english } = await response.json();
        speechText = english;
        setSpokenEnglish(english);
        setStage('áudio');
      }
      await synthesize(speechText, language);
    } catch (err) { setPhotoError(err.message); }
    finally { setStage(''); }
  }

  async function consult(event) {
    event.preventDefault();
    if (!context || !question || consulting) return;
    setGuidance(null); setGuideError(''); setConsulting(true);
    try { setGuidance(await (await request('/api/guidance', jsonPost({ context, question }))).json()); }
    catch (err) { setGuideError(err.message); }
    finally { setConsulting(false); }
  }

  return <>
    <header className="mast"><div className="frame mast-inner">
      <a className="wordmark" href="/" aria-label="ViraFrase, início"><img className="mark" src={brandIcon} alt="" width="35" height="35" />ViraFrase</a>
      <nav className="mast-links" aria-label="Ajuda">
        <a href="#sobre">Sobre e como usar</a>
        <button type="button" ref={guideTrigger} onClick={() => dialog.current?.showModal()}>Guia rápido</button>
      </nav>
    </div></header>
    <QuickGuide dialog={dialog} onClose={closeGuide} />
    <main className="frame">
      <section className="intro" aria-labelledby="title">
        <p className="eyebrow">IA GENERATIVA APLICADA À EDUCAÇÃO</p>
        <h1 id="title">Uma foto. Uma descrição.<br />Um jeito de ouvir.</h1>
        <p>Transforme uma imagem didática em descrição em inglês, tradução em português e áudio. Depois, consulte o que destacar de acordo com o contexto da aula.</p>
      </section>
      <div className="panels">
        <section className="panel" aria-label="Descrição e áudio da imagem">
          <PanelTitle number="01" title="Descrever a foto" subtitle="A IA faz um rascunho. Tu podes revisar antes de ouvir." />
          <section className="example-library" aria-labelledby="library-title">
            <h3 id="library-title">Biblioteca de exemplos</h3>
            <p className="subtle">Escolhe uma imagem pronta ou envia uma foto tua logo abaixo.</p>
            <div className="example-grid">
              {examples.map(example => <button type="button" className="example-card" key={example.file}
                aria-pressed={activeExample === example.file} disabled={!!stage} onClick={() => chooseExample(example)}>
                <img src={example.url} alt="" width="160" height="90" loading="lazy" />
                <span className="example-title">{example.title}</span>
                <span className="example-kind">{example.kind}</span>
              </button>)}
            </div>
          </section>
          <label className="inputlabel" htmlFor="photo">Arquivo da imagem</label>
          <input id="photo" ref={fileInput} type="file" accept="image/jpeg,image/png" onChange={selectFile} disabled={!!stage} aria-describedby="file-note" />
          <p id="file-note" className="subtle">JPEG ou PNG · até 8 MB · só nesta sessão; a foto não é arquivada.</p>
          {stage === 'exemplo' && <p className="state" role="status">Abrindo o exemplo.</p>}
          {preview && <img className="preview" src={preview} alt="Prévia do arquivo escolhido" />}
          {file && <p className="subtle" role="status">Imagem selecionada: {activeExample ? examples.find(e => e.file === activeExample)?.title : file.name}</p>}
          <button type="button" disabled={!file || !!stage} onClick={describe}>Gerar descrição e tradução</button>
          {stage === 'descrição' && <p className="state" role="status">Analisando e traduzindo. A primeira execução pode levar mais tempo.</p>}
          {result && <div className="outputs">
            <p className="field-title">Descrição original · inglês</p><p className="English" lang="en">{result.original}</p>
            <label htmlFor="draft" className="inputlabel">Tradução editável · português</label>
            <textarea id="draft" value={draft} disabled={!!stage} onChange={e => { setDraft(e.target.value); setSpokenEnglish(null); setAudio(null); }}
              rows="3" maxLength="700" />
            <fieldset className="voice-options">
              <legend className="field-title">Gerar áudio em:</legend>
              <div className="row">
                <button type="button" className="secondary" disabled={!draft.trim() || !!stage} onClick={() => speak('pt-BR')}><span aria-hidden="true">🇧🇷</span> Português</button>
                <button type="button" className="secondary" disabled={!draft.trim() || !!stage} onClick={() => speak('en-US')}><span aria-hidden="true">🇺🇸</span> Inglês</button>
              </div>
            </fieldset>
            <p className="subtle">Em inglês, o áudio lê a tradução do teu texto revisado, não a descrição original.</p>
            <span className="timing" aria-label="Tempo de processamento">Descrição: {(result.times.totalMs / 1000).toFixed(1).replace('.', ',')} s</span>
            {stage === 'tradução do áudio' && <p className="state" role="status">Traduzindo o texto revisado para o inglês.</p>}
            {spokenEnglish !== null && <div className="spoken-english">
              <label className="inputlabel" htmlFor="spoken-english">Texto da narração em inglês</label>
              <textarea id="spoken-english" lang="en" rows="2" maxLength="700" value={spokenEnglish}
                disabled={!!stage} onChange={e => { setSpokenEnglish(e.target.value); if (audio?.language === 'en-US') setAudio(null); }} />
              <div className="row">
                <button type="button" className="secondary" disabled={!spokenEnglish.trim() || !!stage} onClick={repeatReviewedEnglish}>Gerar áudio com este inglês</button>
              </div>
            </div>}
            {stage === 'áudio' && <p className="state" role="status">Gerando áudio no serviço local.</p>}
            {audio && audioUrl && <div className="listen">
              <p className="field-title">Áudio em {audio.language === 'en-US' ? 'inglês' : 'português'}</p>
              <audio aria-label={audio.language === 'en-US' ? 'Áudio da descrição em inglês' : 'Áudio da descrição em português'} controls src={audioUrl} />
              <a href={audioUrl} download={`virafrase-descricao-${audio.language.toLowerCase()}.wav`}>Baixar WAV</a>
            </div>}
          </div>}
          {photoError && <p className="error" role="alert">{photoError}</p>}
        </section>

        <section className="panel" aria-label="Orientações para revisar">
          <PanelTitle number="02" title="Consultar orientação" subtitle="A base de consulta é independente do que a IA viu na foto." />
          <form onSubmit={consult}>
            <label className="inputlabel" htmlFor="context">Como a imagem será usada?</label>
            <select id="context" value={context} onChange={e => { setContext(e.target.value); setGuidance(null); }} disabled={!options || consulting}>
              <option value="">Escolha um contexto</option>
              {options?.contexts.map(x => <option value={x.id} key={x.id}>{x.label}</option>)}
            </select>
            <label className="inputlabel spaced" htmlFor="question">O que tu queres saber?</label>
            <select id="question" value={question} onChange={e => { setQuestion(e.target.value); setGuidance(null); }} disabled={!options || consulting}>
              <option value="">Escolha uma pergunta</option>
              {options?.questions.map(x => <option value={x.id} key={x.id}>{x.label}</option>)}
            </select>
            <button className="consult" disabled={!context || !question || consulting}>Consultar base</button>
          </form>
          {consulting && <p className="state" role="status">Buscando na base local.</p>}
          {guidance && <div className="answer" role="status">
            <p className="field-title">{guidance.found ? `ORIENTAÇÃO ${guidance.id}` : 'SEM REGISTRO PARA ESTA CONSULTA'}</p>
            <p>{guidance.answer}</p><a href={guidance.source.url} target="_blank" rel="noreferrer">{guidance.source.label}</a>
          </div>}
          {guideError && <p role="alert" className="error">{guideError}</p>}
        </section>
      </div>
      <About />
      <footer>Modo local · CPU · Protótipo acadêmico · A descrição é um rascunho e não certifica acessibilidade.</footer>
    </main>
  </>;
}
createRoot(document.getElementById('root')).render(<App />);
