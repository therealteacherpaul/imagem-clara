import React, { useEffect, useState } from 'react';
import { createRoot } from 'react-dom/client';
import './style.css';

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

function App() {
  const [file, setFile] = useState(null);
  const preview = useObjectUrl(file);
  const [result, setResult] = useState(null);
  const [draft, setDraft] = useState('');
  const [audio, setAudio] = useState(null);
  const audioUrl = useObjectUrl(audio);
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

  function selectFile(event) {
    const selected = event.target.files?.[0];
    if (!selected) return;
    setResult(null); setDraft(''); setAudio(null); setFile(null); setPhotoError('');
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
    setPhotoError(''); setResult(null); setDraft(''); setAudio(null); setStage('descrição');
    try {
      const response = await request('/api/describe', { method: 'POST', headers: { 'Content-Type': file.type }, body: file });
      const data = await response.json();
      setResult(data); setDraft(data.translated);
    } catch (err) { setPhotoError(err.message); }
    finally { setStage(''); }
  }

  async function speak() {
    if (!draft.trim() || stage) return;
    setPhotoError(''); setAudio(null); setStage('áudio');
    try { setAudio(await (await request('/api/speak', jsonPost({ text: draft }))).blob()); }
    catch (err) { setPhotoError(err.message); }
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
      <a className="wordmark" href="/" aria-label="Imagem Clara, início"><span className="mark" aria-hidden="true">◉</span>Imagem Clara</a>
      <span className="local">Modo local · CPU</span>
    </div></header>
    <main className="frame">
      <section className="intro" aria-labelledby="title">
        <p className="eyebrow">IA GENERATIVA APLICADA À EDUCAÇÃO</p>
        <h1 id="title">Uma foto. Uma descrição.<br />Um jeito de ouvir.</h1>
        <p>Transforme uma imagem didática em descrição em inglês, tradução em português e áudio. Depois, consulte o que destacar de acordo com o contexto da aula.</p>
      </section>
      <div className="panels">
        <section className="panel" aria-label="Descrição e áudio da imagem">
          <PanelTitle number="01" title="Descrever a foto" subtitle="A IA faz um rascunho. Tu podes revisar antes de ouvir." />
          <label className="inputlabel" htmlFor="photo">Arquivo da imagem</label>
          <input id="photo" type="file" accept="image/jpeg,image/png" onChange={selectFile} disabled={!!stage} aria-describedby="file-note" />
          <p id="file-note" className="subtle">JPEG ou PNG · até 8 MB · a foto não é arquivada.</p>
          {preview && <img className="preview" src={preview} alt="Prévia do arquivo escolhido" />}
          <button type="button" disabled={!file || !!stage} onClick={describe}>Gerar descrição e tradução</button>
          {stage === 'descrição' && <p className="state" role="status">Analisando e traduzindo. A primeira execução pode levar mais tempo.</p>}
          {result && <div className="outputs">
            <p className="field-title">Descrição original · inglês</p><p className="English" lang="en">{result.original}</p>
            <label htmlFor="draft" className="inputlabel">Tradução editável · português</label>
            <textarea id="draft" value={draft} disabled={!!stage} onChange={e => { setDraft(e.target.value); setAudio(null); }}
              rows="3" maxLength="700" />
            <div className="row"><button type="button" className="secondary" disabled={!draft.trim() || !!stage} onClick={speak}>Gerar áudio em português</button>
              <span className="timing" aria-label="Tempo de processamento">{(result.times.totalMs / 1000).toFixed(1).replace('.', ',')} s</span></div>
            {stage === 'áudio' && <p className="state" role="status">Gerando áudio no serviço local.</p>}
            {audioUrl && <div className="listen"><audio aria-label="Áudio da descrição em português" controls src={audioUrl} /><a href={audioUrl} download="imagem-clara-descricao.wav">Baixar WAV</a></div>}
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
      <footer>Protótipo acadêmico · A descrição é um rascunho e não certifica acessibilidade.</footer>
    </main>
  </>;
}
createRoot(document.getElementById('root')).render(<App />);
