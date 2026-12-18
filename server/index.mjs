import express from 'express';
import { resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createGuidanceDb } from './guidance.mjs';
import { caption, translate, translateToEnglish, checkModels, ImageError } from './models.mjs';

const dist = fileURLToPath(new URL('../dist/', import.meta.url));
const tts = (process.env.TTS_URL || 'http://127.0.0.1:5001').replace(/\/$/, '');
const app = express();
const db = createGuidanceDb();
let busy = false;
app.disable('x-powered-by');
app.use((_req, res, next) => {
  res.set('X-Content-Type-Options', 'nosniff');
  res.set('Referrer-Policy', 'no-referrer');
  res.set('Content-Security-Policy', "default-src 'self'; img-src 'self' blob:; media-src 'self' blob:; frame-ancestors 'none'; base-uri 'self'");
  next();
});
app.use('/api', (_req, res, next) => { res.set('Cache-Control', 'no-store'); next(); });
app.use('/api', express.json({ limit: '12kb' }));

function inputText(value, max) {
  return typeof value === 'string' && value.trim().length > 0 && value.trim().length <= max ? value.trim() : null;
}
function delayError(res) { return res.status(429).json({ error: 'Outro processamento está em andamento. Tente novamente em instantes.' }); }

app.get('/api/health', async (_req, res) => {
  const modelsPresent = checkModels();
  const audio = await fetch(tts + '/health', { signal: AbortSignal.timeout(1800) }).then(x => x.ok).catch(() => false);
  res.status(modelsPresent && audio ? 200 : 503).json({ ok: modelsPresent && audio, modelFiles: modelsPresent, audio, device: 'cpu' });
});
app.get('/api/guidance/options', (_req, res) => res.json(db.options));
app.post('/api/guidance', (req, res) => {
  const result = db.lookup(req.body?.context, req.body?.question);
  if (!result.valid) return res.status(400).json({ error: 'Escolha um contexto e uma pergunta da lista.' });
  res.json(result);
});
app.post('/api/describe', (req, res, next) => {
  if (!req.is(['image/jpeg', 'image/png'])) return res.status(415).json({ error: 'Envie uma imagem JPEG ou PNG.' });
  next();
}, express.raw({ type: ['image/jpeg', 'image/png'], limit: '8mb' }), async (req, res, next) => {
  if (busy) return delayError(res);
  busy = true;
  const t0 = performance.now();
  try {
    const original = await caption(req.body);
    const t1 = performance.now();
    const translated = await translate(original);
    const t2 = performance.now();
    res.json({ original, translated, sourceLanguage: 'en', targetLanguage: 'pt-BR',
      times: { captionMs: Math.round(t1 - t0), translationMs: Math.round(t2 - t1), totalMs: Math.round(t2 - t0) }, nodePeakRssKiB: process.resourceUsage().maxRSS });
  } catch (err) {
    if (err instanceof ImageError) return res.status(400).json({ error: err.message });
    next(err);
  } finally { busy = false; }
});
app.post('/api/translate-to-english', async (req, res, next) => {
  const value = inputText(req.body?.text, 700);
  if (!value) return res.status(400).json({ error: 'Digite um texto em português de até 700 caracteres.' });
  if (busy) return delayError(res);
  busy = true;
  try {
    const english = await translateToEnglish(value);
    if (!inputText(english, 700)) return res.status(400).json({ error: 'A tradução ficou longa demais para o áudio. Encurte o texto revisado.' });
    res.json({ english });
  } catch (err) {
    next(err);
  } finally {
    busy = false;
  }
});
app.post('/api/speak', async (req, res) => {
  const value = inputText(req.body?.text, 700);
  if (!value) return res.status(400).json({ error: 'Digite um texto de até 700 caracteres para ouvir.' });
  const language = req.body?.language === undefined ? 'pt-BR' : req.body.language;
  if (!['pt-BR', 'en-US'].includes(language)) return res.status(400).json({ error: 'Escolha português (Brasil) ou inglês (EUA).' });
  try {
    const response = await fetch(tts + '/speak', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text: value, language }), signal: AbortSignal.timeout(60_000),
    });
    if (!response.ok) {
      return res.status(response.status === 429 ? 429 : 502).json({ error: 'O serviço de voz está ocupado ou indisponível. Tente novamente.' });
    }
    const audio = Buffer.from(await response.arrayBuffer());
    if (audio.toString('ascii', 0, 4) !== 'RIFF' || audio.length > 10_000_000 || response.headers.get('X-Audio-Language') !== language) throw new Error('invalid WAV');
    res.set('Content-Type', 'audio/wav').set('X-Audio-Language', language).set('X-TTS-MS', response.headers.get('X-TTS-MS') || '0')
      .set('X-TTS-RSS-KIB', response.headers.get('X-TTS-RSS-KIB') || '0').send(audio);
  } catch (err) {
    console.error('Speech:', err.message);
    res.status(502).json({ error: 'Não foi possível gerar o áudio. Confira se o serviço de voz está ativo.' });
  }
});

app.use('/api', (_req, res) => res.status(404).json({ error: 'Rota não encontrada.' }));
app.use(express.static(resolve(dist), { index: 'index.html' }));
app.use((err, _req, res, next) => {
  if (res.headersSent) return next(err);
  if (err.type === 'entity.too.large') return res.status(413).json({ error: 'Arquivo muito grande. O limite da foto é 8 MB.' });
  if (err.status === 400) return res.status(400).json({ error: 'O pedido não pôde ser lido.' });
  console.error('Request:', err.message);
  res.status(503).json({ error: 'Não foi possível processar. Confira se os modelos locais foram preparados e tente novamente.' });
});
const port = Number(process.env.PORT || 3000);
const server = app.listen(port, process.env.HOST || '127.0.0.1', () => console.log(`Imagem Clara: porta ${port}`));
for (const signal of ['SIGINT', 'SIGTERM']) process.once(signal, () => server.close(() => { db.close(); process.exit(0); }));
