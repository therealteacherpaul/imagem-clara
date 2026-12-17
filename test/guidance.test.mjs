import test from 'node:test';
import assert from 'node:assert/strict';
import { createGuidanceDb } from '../server/guidance.mjs';

test('mudar o contexto altera a orientação e preserva a referência', () => {
  const db = createGuidanceDb();
  try {
    const a = db.lookup('atividade', 'incluir');
    const b = db.lookup('decorativa', 'incluir');
    assert.equal(a.id, 'ATV-01');
    assert.equal(b.id, 'DEC-01');
    assert.notEqual(a.answer, b.answer);
    assert.match(b.source.url, /decorative\/$/);
  } finally { db.close(); }
});

test('distingue combinação não cadastrada de entrada inválida', () => {
  const db = createGuidanceDb();
  try {
    assert.deepEqual(db.lookup('inválido', 'incluir'), { valid: false });
    assert.deepEqual(db.lookup("atividade' OR '1'='1", 'incluir'), { valid: false });
    assert.equal(db.lookup('decorativa', 'posicao').found, false);
    assert.equal(db.lookup('decorativa', 'posicao').valid, true);
  } finally { db.close(); }
});
