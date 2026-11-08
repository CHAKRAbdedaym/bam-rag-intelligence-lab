export async function api<T>(path: string, body?: unknown, method?: string): Promise<T> {
  let r: Response;
  try {
    r = await fetch('/api/v1/' + path, {
      method: method || (body ? 'POST' : 'GET'),
      headers: { 'Content-Type': 'application/json' },
      body: body ? JSON.stringify(body) : undefined,
    });
  } catch {
    throw Error('Connexion au serveur impossible. Vérifiez que le backend est démarré.');
  }
  if (!r.ok) {
    const e = await r.json().catch(() => null);
    throw Error(
      typeof e?.detail === 'string'
        ? e.detail
        : r.status >= 500
          ? 'Le serveur est temporairement indisponible. Réessayez dans quelques instants.'
          : 'La demande est invalide. Vérifiez les champs saisis.',
    );
  }
  return r.json();
}
