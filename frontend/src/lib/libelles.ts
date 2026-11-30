export const INTENTS: Record<string, string> = {
  attestation: 'Attestation', notes: 'Notes', absence: 'Absence',
  inscription: 'Inscription', reclamation: 'Réclamation', question: 'Question',
}
export const OUTILS: Record<string, string> = {
  create_certificate: 'Créer une attestation', create_ticket: 'Créer un ticket', draft_reply: 'Répondre à l’étudiant',
}
export const CHAMPS: Record<string, string> = {
  cne: 'CNE', full_name: 'Nom complet', cert_type: 'Type d’attestation', category: 'Catégorie', priority: 'Priorité',
  title: 'Titre', description: 'Description', reply_subject: 'Objet de la réponse', reply_body: 'Réponse', missing_info: 'Informations à demander',
}
export const CHOIX: Record<string, Record<string, string>> = {
  cert_type: { scolarite: 'Scolarité', reussite: 'Réussite' },
  priority: { basse: 'Basse', normale: 'Normale', haute: 'Haute' },
  category: { notes: 'Notes', absence: 'Absence', inscription: 'Inscription', reclamation: 'Réclamation', support: 'Support', autre: 'Autre' },
}
export const STATUTS: Record<string, string> = {
  en_cours: 'En cours', attente: 'À approuver', execution: 'Exécution', termine: 'Terminé', rejete: 'Rejeté', erreur: 'À traiter manuellement',
}
export const STATUTS_TICKET: Record<string, string> = { ouvert: 'Ouvert', en_cours: 'En cours', resolu: 'Résolu' }
export const FOURNISSEURS: Record<string, string> = { gemini: 'Gemini', groq: 'Groq', demo: 'Démo (sans LLM)' }
export const pct = (x: number) => `${Math.round(x * 100)} %`
export const dateHeure = (s: string) => new Date(s).toLocaleString('fr-FR', { dateStyle: 'short', timeStyle: 'short' })
