import test from 'node:test';
import assert from 'node:assert/strict';
import sharp from 'sharp';
import { normalizeImage, ImageError } from '../server/models.mjs';

test('normaliza imagem válida em JPEG com tamanho limitado', async () => {
  const raw = await sharp({create:{width:900,height:450,channels:3,background:'#a83c47'}}).png().toBuffer();
  const clean = await normalizeImage(raw);
  const meta = await sharp(clean).metadata();
  assert.equal(meta.format, 'jpeg');
  assert.equal(meta.width, 640);
  assert.equal(meta.height, 320);
});

test('rejeita arquivos falsos ou formatos fora do combinado', async () => {
  await assert.rejects(normalizeImage(Buffer.from('não é uma imagem')), ImageError);
  const webp = await sharp({create:{width:4,height:4,channels:3,background:'#bbccee'}}).webp().toBuffer();
  await assert.rejects(normalizeImage(webp), ImageError);
});
