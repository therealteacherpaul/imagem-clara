import { env, pipeline, RawImage } from '@huggingface/transformers';
import sharp from 'sharp';
import { join, resolve } from 'node:path';
import { existsSync } from 'node:fs';

export const MODEL_ROOT = resolve(process.env.MODEL_DIR || '.runtime/models');
export const VISION = 'Xenova/vit-gpt2-image-captioning';
export const TRANS = 'Xenova/opus-mt-en-ROMANCE';
export const TRANS_EN = 'Xenova/opus-mt-ROMANCE-en';
env.allowLocalModels = true;
env.allowRemoteModels = false;
env.localModelPath = MODEL_ROOT;
env.useFSCache = false;
if (env.backends.onnx?.logLevel !== undefined) env.backends.onnx.logLevel = 'error';

export function checkModels() {
  return [VISION, TRANS, TRANS_EN].every(id => ['config.json', 'tokenizer.json',
    'onnx/encoder_model_quantized.onnx', 'onnx/decoder_model_merged_quantized.onnx']
    .every(file => existsSync(join(MODEL_ROOT, id, file))));
}

let captioner, translator, translatorEn;
function load(task, id) {
  return pipeline(task, id, { device: 'cpu', dtype: 'q8', session_options: {
    executionProviders: ['cpu'], intraOpNumThreads: 2, interOpNumThreads: 1,
  } });
}

export async function normalizeImage(bytes) {
  if (!Buffer.isBuffer(bytes) || !bytes.length) throw new ImageError('Selecione uma imagem JPEG ou PNG.');
  try {
    const input = sharp(bytes, { limitInputPixels: 20_000_000, failOn: 'error', animated: false });
    const meta = await input.metadata();
    if (!['jpeg', 'png'].includes(meta.format) || !meta.width || !meta.height) throw new Error('unsupported image');
    return await input.rotate().resize({
      width: 640, height: 640, fit: 'inside', withoutEnlargement: true,
    }).flatten({ background: '#ffffff' }).jpeg({ quality: 85 }).toBuffer();
  } catch {
    throw new ImageError('Não consegui ler a imagem. Use JPEG ou PNG válido, com até 20 megapixels.');
  }
}

export class ImageError extends Error {}

export async function caption(bytes) {
  const jpeg = await normalizeImage(bytes);
  captioner ??= load('image-to-text', VISION).catch(e => { captioner = undefined; throw e; });
  const model = await captioner;
  const image = await RawImage.fromBlob(new Blob([jpeg], { type: 'image/jpeg' }));
  const out = await model(image, { max_new_tokens: 28, num_beams: 1, do_sample: false });
  const text = out[0]?.generated_text?.trim();
  if (!text) throw new Error('Caption model returned empty text');
  return text;
}

export async function translate(en) {
  translator ??= load('translation', TRANS).catch(e => { translator = undefined; throw e; });
  const model = await translator;
  // OPUS-MT uses a language token in the input for multilingual targets.
  const out = await model('>>pt_BR<< ' + en, { max_new_tokens: 80, num_beams: 1, do_sample: false });
  const text = out[0]?.translation_text?.trim();
  if (!text) throw new Error('Translation model returned empty text');
  return text;
}

export async function translateToEnglish(pt) {
  translatorEn ??= load('translation', TRANS_EN).catch(e => { translatorEn = undefined; throw e; });
  const model = await translatorEn;
  // ROMANCE-en has only one target language; it does not need a target prefix.
  const out = await model(pt, { max_new_tokens: 400, num_beams: 1, do_sample: false });
  const text = out[0]?.translation_text?.trim();
  if (!text) throw new Error('English translation model returned empty text');
  return text;
}
