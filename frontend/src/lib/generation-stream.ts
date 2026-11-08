/** Lecture incrémentale NDJSON, y compris UTF-8 fragmenté et dernière ligne sans saut. */
export async function readGenerationStream<
  T extends { done?: boolean; error?: string; error_code?: string; provider_http_status?: number },
>(response: Response, onEvent: (event: T) => void): Promise<void> {
  if (!response.body) throw Error('Le serveur n’a pas fourni de flux de réponse.');
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = '';
  let completed = false;
  const consume = (line: string) => {
    if (!line.trim()) return;
    let event: T;
    try {
      event = JSON.parse(line);
      if (!event || typeof event !== 'object') throw new Error();
    } catch {
      throw Error('Flux de génération illisible : réponse NDJSON invalide.');
    }
    if (event.error) {
      const code = event.error_code
        ? ` [${event.error_code}${event.provider_http_status ? ` · Google ${event.provider_http_status}` : ''}]`
        : '';
      throw Error(event.error + code);
    }
    if (event.done) completed = true;
    onEvent(event);
  };
  try {
    while (true) {
      const { done, value } = await reader.read();
      buffer += done ? decoder.decode() : decoder.decode(value, { stream: true });
      const lines = buffer.split('\n');
      buffer = lines.pop() || '';
      for (const line of lines) consume(line);
      if (done) {
        consume(buffer);
        break;
      }
    }
    if (!completed)
      throw Error(
        'Flux Gemini interrompu avant la confirmation de fin. La réponse partielle n’est pas enregistrée.',
      );
  } finally {
    try {
      await reader.cancel();
    } finally {
      reader.releaseLock();
    }
  }
}
