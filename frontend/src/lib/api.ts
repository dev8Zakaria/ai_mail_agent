export type Entite = { type: 'NOM' | 'CNE' | 'DATE'; texte: string; valeur: string; debut: number; fin: number }
export type Analyse = {
  intent: string; confiance: number; incertain: boolean; modele_intent: string
  scores: { intent: string; score: number }[]
  nb_tokens: number; nb_phrases: number; tokens: string[]; entites: Entite[]
  nom: string | null; cne: string | null; date: string | null
  urgence: { niveau: 'normale' | 'moyenne' | 'haute'; motifs: string[] }; sentiment: string
}
export type Etape = { type: string; titre: string; detail: string; heure: string; fournisseur?: string }
export type Args = Record<string, string | string[]>
export type Proposition = { outil: string; args: Args; fournisseur: string }
export type Resultat = { outil: string; reponse: { objet: string; corps: string }; attestation?: string; ticket?: string }
export type Vue = {
  run_id: string; statut: string; analyse: Analyse | null; etapes: Etape[]
  proposition: Proposition | null; resultat: Resultat | null
}
export type RunResume = { id: string; cree: string; extrait: string; statut: string; intent: string | null; intent_corrige: string | null }
export type RunDetail = { id: string; email: string; statut: string; intent: string | null; intent_corrige: string | null; data: Vue }
export type Ticket = { id: string; run_id: string; cree: string; categorie: string; priorite: string; titre: string; description: string; statut: string }
export type Attestation = { id: string; run_id: string; cree: string; cne: string; type: string; nom: string | null; filiere: string | null; niveau: string | null }
export type Etudiant = { cne: string; nom: string; filiere: string; niveau: string; statut: string; valide: number }
export type Sante = { fournisseurs: string[]; demo: boolean; modeles: Record<string, string>; embeddings: boolean }
export type Modele = {
  accuracy: number; macro_f1: number; confusion: number[][]
  par_intention: { intent: string; precision: number; rappel: number; f1: number }[]
}
export type Scenario = { titre: string; attendu: string; obtenu: string | null; ok: boolean; intent: string; erreur: string | null }
export type Evaluation = {
  corrections_en_attente: number
  classification: { nb_emails: number; nb_corrections: number; modele_retenu: string; intents: string[]; modeles: Record<string, Modele>
    entites: Record<string, { exactitude: number; precision: number; rappel: number }> }
  scenarios: Record<string, { reussite: number; intent: number; entites: Record<string, number>; duree_moyenne: number; date: string; details: Scenario[] }>
}

async function lire<T>(r: Response): Promise<T> {
  if (!r.ok) {
    const d = await r.json().catch(() => null)
    throw new Error(typeof d?.detail === 'string' ? d.detail : `Erreur ${r.status} : vérifiez que le serveur Python est démarré.`)
  }
  return r.json()
}
export const get = <T,>(u: string) => fetch('/api' + u).then((r) => lire<T>(r))
export const envoyer = <T,>(u: string, body?: unknown, method = 'POST') =>
  fetch('/api' + u, { method, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body ?? {}) }).then((r) => lire<T>(r))
export const extraire = (f: File) => {
  const d = new FormData()
  d.append('fichier', f)
  return fetch('/api/extraire', { method: 'POST', body: d }).then((r) => lire<{ texte: string }>(r))
}

/** Lit le flux SSE d'un traitement (POST, donc EventSource n'est pas utilisable). */
export async function lancer(
  email: string,
  on: { analyse: (a: Analyse) => void; etape: (e: Etape) => void; fin: (v: Vue) => void },
) {
  const r = await fetch('/api/runs', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ email }) })
  if (!r.ok || !r.body) { await lire(r); return }
  const lecteur = r.body.pipeThrough(new TextDecoderStream()).getReader()
  let tampon = ''
  let fini = false
  for (;;) {
    const { done, value } = await lecteur.read()
    if (done) break
    tampon += value
    const blocs = tampon.split('\n\n')
    tampon = blocs.pop() ?? ''
    for (const b of blocs) {
      const ev = /^event: (.+)$/m.exec(b)?.[1]
      const data = /^data: (.+)$/m.exec(b)?.[1]
      if (!ev || !data) continue
      const d = JSON.parse(data)
      if (ev === 'analyse') on.analyse(d)
      else if (ev === 'etape') on.etape(d)
      else if (ev === 'fin') { fini = true; on.fin(d) }
      else if (ev === 'erreur') throw new Error(d.message)
    }
  }
  if (!fini) throw new Error('La connexion a été interrompue.')
}
