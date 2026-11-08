import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readGenerationStream } from '../src/lib/generation-stream.ts';

function response(text: string, step = 1) {
  const bytes = new TextEncoder().encode(text);
  return new Response(
    new ReadableStream({
      start(controller) {
        for (let i = 0; i < bytes.length; i += step) controller.enqueue(bytes.slice(i, i + step));
        controller.close();
      },
    }),
  );
}

test('UTF-8 fragmenté, sources et fin sans saut de ligne', async () => {
  const events: unknown[] = [];
  await readGenerationStream(
    response('{"sources":{}}\n{"text":"Réponse française"}\n{"done":true}'),
    (e) => events.push(e),
  );
  assert.deepEqual(events, [{ sources: {} }, { text: 'Réponse française' }, { done: true }]);
});

test('quota NDJSON après réponse partielle : code et statut conservés', async () => {
  await assert.rejects(
    readGenerationStream(
      response(
        '{"text":"Début"}\n{"error":"Quota épuisé","error_code":"GEMINI_QUOTA_EXHAUSTED","provider_http_status":429}\n',
      ),
      () => {},
    ),
    /Quota épuisé.*GEMINI_QUOTA_EXHAUSTED.*429/,
  );
});

test('fin prématurée sans done refusée', async () => {
  await assert.rejects(
    readGenerationStream(response('{"text":"Partiel"}\n'), () => {}),
    /interrompu avant la confirmation/,
  );
});

test('JSON corrompu explicitement refusé', async () => {
  await assert.rejects(
    readGenerationStream(response('{"text":'), () => {}),
    /NDJSON invalide/,
  );
});

test('réponse sans body explicitement refusée', async () => {
  await assert.rejects(
    readGenerationStream(new Response(null), () => {}),
    /pas fourni de flux/,
  );
});
