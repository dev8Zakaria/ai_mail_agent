import { useState } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { AlertTriangle, Bot, Check, CircleX, Download, Eye, FileSearch, Loader2, Pencil, ScanText, ShieldCheck, ShieldX, X } from 'lucide-react'
import { Link } from 'react-router-dom'
import { toast } from 'sonner'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Textarea } from '@/components/ui/textarea'
import { envoyer, type Analyse, type Args, type Etape, type Proposition, type Resultat, type Vue } from '@/lib/api'
import { CHAMPS, CHOIX, FOURNISSEURS, INTENTS, OUTILS, pct } from '@/lib/libelles'

const COULEURS: Record<string, string> = {
  NOM: 'bg-sky-500/20 ring-sky-500/40', CNE: 'bg-violet-500/20 ring-violet-500/40', DATE: 'bg-amber-500/25 ring-amber-500/40',
}

export function EmailSurligne({ texte, analyse }: { texte: string; analyse: Analyse | null }) {
  const out = []
  let pos = 0
  // Les positions Python comptent des points de code : on découpe de la même façon.
  const c = Array.from(texte)
  for (const e of analyse?.entites ?? []) {
    if (e.debut < pos) continue
    out.push(c.slice(pos, e.debut).join(''))
    out.push(
      <mark key={e.debut} className={`rounded px-1 text-foreground ring-1 ${COULEURS[e.type]}`} title={`${e.type} : ${e.valeur}`}>
        {c.slice(e.debut, e.fin).join('')}<sup className="ml-1 text-[0.6rem] font-medium opacity-70">{e.type}</sup>
      </mark>,
    )
    pos = e.fin
  }
  out.push(c.slice(pos).join(''))
  return <p className="text-sm leading-7 break-words whitespace-pre-wrap">{out}</p>
}

export function BadgeUrgence({ niveau }: { niveau: string }) {
  return <Badge variant={niveau === 'haute' ? 'destructive' : niveau === 'moyenne' ? 'secondary' : 'outline'}>Urgence {niveau}</Badge>
}

export function AnalyseCard({ a, runId, corrige }: { a: Analyse; runId?: string; corrige?: string | null }) {
  const qc = useQueryClient()
  const [choix, setChoix] = useState(corrige ?? a.intent)
  const m = useMutation({
    mutationFn: (intent: string) => envoyer(`/runs/${runId}/intention`, { intent }),
    onSuccess: () => { toast.success('Intention enregistrée. Elle servira au prochain réentraînement.'); qc.invalidateQueries() },
    onError: (e) => { setChoix(corrige ?? a.intent); toast.error(e.message) },
  })
  return (
    <Card>
      <CardHeader>
        <CardTitle>Analyse NLP</CardTitle>
        <CardDescription>{a.nb_tokens} tokens · {a.nb_phrases} phrase(s) · calcul local ({a.modele_intent})</CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="flex flex-wrap gap-2">
          <Badge>{INTENTS[a.intent]} · {pct(a.confiance)}</Badge>
          <BadgeUrgence niveau={a.urgence.niveau} />
          <Badge variant="outline">Ton {a.sentiment}</Badge>
          {a.incertain && <Badge variant="secondary"><AlertTriangle /> À vérifier</Badge>}
        </div>
        <div className="space-y-1.5">
          {a.scores.slice(0, 3).map((s) => (
            <div key={s.intent} className="grid grid-cols-[6rem_1fr_3rem] items-center gap-2 text-xs">
              <span className="text-muted-foreground">{INTENTS[s.intent]}</span>
              <div className="h-1.5 overflow-hidden rounded-full bg-muted"><div className="h-full rounded-full bg-primary" style={{ width: pct(s.score).replace(' ', '') }} /></div>
              <span className="text-right tabular-nums">{pct(s.score)}</span>
            </div>
          ))}
        </div>
        <dl className="grid grid-cols-3 gap-3 text-sm">
          {([['Nom', a.nom], ['CNE', a.cne], ['Date', a.date]] as const).map(([k, v]) => (
            <div key={k} className="min-w-0"><dt className="text-xs text-muted-foreground">{k}</dt><dd className="truncate font-medium">{v ?? '—'}</dd></div>
          ))}
        </dl>
        {runId && (
          <div className="flex items-center gap-2 border-t pt-3">
            <Label className="shrink-0 text-xs text-muted-foreground">Intention correcte</Label>
            <Select value={choix} onValueChange={(v) => { setChoix(v); m.mutate(v) }}>
              <SelectTrigger size="sm" className="w-40" aria-label="Corriger l’intention"><SelectValue /></SelectTrigger>
              <SelectContent>{Object.entries(INTENTS).map(([k, v]) => <SelectItem key={k} value={k}>{v}</SelectItem>)}</SelectContent>
            </Select>
          </div>
        )}
      </CardContent>
    </Card>
  )
}

const ICONES: Record<string, typeof Bot> = {
  analyse: ScanText, decision: Bot, recherche: FileSearch, refus: ShieldX, alerte: AlertTriangle,
  approbation: ShieldCheck, execution: Check, rejet: X, erreur: CircleX,
}

export function Etapes({ etapes, actif }: { etapes: Etape[]; actif?: boolean }) {
  return (
    <Card>
      <CardHeader><CardTitle>Étapes de l’agent</CardTitle></CardHeader>
      <CardContent>
        <ol className="space-y-3" aria-live="polite">
          {etapes.map((e, i) => {
            const I = ICONES[e.type] ?? Bot
            return (
              <li key={i} className="flex gap-3 text-sm">
                <span className={`mt-0.5 grid size-6 shrink-0 place-items-center rounded-full border ${['erreur', 'refus'].includes(e.type) ? 'border-destructive/40 text-destructive' : 'text-muted-foreground'}`}><I className="size-3.5" /></span>
                <div className="min-w-0">
                  <p className="font-medium">{e.titre}{e.fournisseur && <Badge variant="outline" className="ml-2">{FOURNISSEURS[e.fournisseur]}</Badge>}</p>
                  {e.detail && <p className="text-xs break-words text-muted-foreground">{e.detail}</p>}
                </div>
              </li>
            )
          })}
          {actif && <li className="flex items-center gap-3 text-sm text-muted-foreground"><Loader2 className="size-6 animate-spin p-1" /> Traitement en cours…</li>}
        </ol>
      </CardContent>
    </Card>
  )
}

function Champ({ nom, valeur, edition, onChange }: { nom: string; valeur: string | string[]; edition: boolean; onChange: (v: string | string[]) => void }) {
  if (Array.isArray(valeur) && !valeur.length && !edition) return null
  const id = `champ-${nom}`
  const texte = Array.isArray(valeur) ? valeur.join(', ') : valeur
  return (
    <div className="space-y-1">
      <Label htmlFor={id} className="text-xs text-muted-foreground">{CHAMPS[nom] ?? nom}</Label>
      {!edition ? <p className="text-sm break-words whitespace-pre-wrap">{CHOIX[nom]?.[texte] ?? texte}</p>
        : CHOIX[nom] ? (
          <Select value={texte} onValueChange={onChange}>
            <SelectTrigger id={id} className="w-full"><SelectValue /></SelectTrigger>
            <SelectContent>{Object.entries(CHOIX[nom]).map(([k, v]) => <SelectItem key={k} value={k}>{v}</SelectItem>)}</SelectContent>
          </Select>
        ) : ['reply_body', 'description'].includes(nom) ? <Textarea id={id} className="min-h-32" value={texte} onChange={(e) => onChange(e.target.value)} />
          : <Input id={id} value={texte} onChange={(e) => onChange(Array.isArray(valeur) ? e.target.value.split(',').map((s) => s.trimStart()) : e.target.value)} />}
    </div>
  )
}

export function PropositionCard({ p, runId, onDone }: { p: Proposition; runId: string; onDone: (v: Vue) => void }) {
  const qc = useQueryClient()
  const [edition, setEdition] = useState(false)
  const [args, setArgs] = useState<Args>(p.args)
  const m = useMutation({
    mutationFn: (decision: 'approuver' | 'rejeter') => {
      const propres = Object.fromEntries(Object.entries(args).map(([k, v]) => [k, Array.isArray(v) ? v.map((s) => s.trim()).filter(Boolean) : v]))
      return envoyer<Vue>(`/runs/${runId}/decision`, { decision, args: decision === 'approuver' ? propres : null })
    },
    onSuccess: (v) => { onDone(v); qc.invalidateQueries() },
    onError: (e) => toast.error(e.message),
  })
  return (
    <Card className="border-primary/40">
      <CardHeader>
        <CardTitle className="flex flex-wrap items-center gap-2">{OUTILS[p.outil]} <Badge variant="secondary">{FOURNISSEURS[p.fournisseur]}</Badge></CardTitle>
        <CardDescription>Votre approbation est requise. Rien n’a encore été exécuté.</CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        {Object.entries(args).sort(([a], [b]) => Number(a.startsWith('reply_')) - Number(b.startsWith('reply_'))).map(([k, v]) => <Champ key={k} nom={k} valeur={v} edition={edition} onChange={(x) => setArgs({ ...args, [k]: x })} />)}
        <div className="flex flex-wrap justify-end gap-2 border-t pt-4">
          <Button variant="outline" disabled={m.isPending} onClick={() => m.mutate('rejeter')}><X /> Rejeter</Button>
          {edition
            ? <Button variant="outline" disabled={m.isPending} onClick={() => { setArgs(p.args); setEdition(false) }}>Annuler les modifications</Button>
            : <Button variant="outline" disabled={m.isPending} onClick={() => setEdition(true)}><Pencil /> Modifier</Button>}
          <Button disabled={m.isPending} onClick={() => m.mutate('approuver')}>{m.isPending ? <Loader2 className="animate-spin" /> : <Check />} Approuver</Button>
        </div>
      </CardContent>
    </Card>
  )
}

export function LiensPdf({ id }: { id: string }) {
  return (
    <div className="flex flex-wrap gap-2">
      <Button asChild size="sm"><a href={`/api/attestations/${id}`} target="_blank" rel="noreferrer"><Eye /> Voir le PDF</a></Button>
      <Button asChild size="sm" variant="outline"><a href={`/api/attestations/${id}`} download={`${id}.pdf`}><Download /> Télécharger</a></Button>
    </div>
  )
}

export function ResultatCard({ r, intent }: { r: Resultat; intent?: string }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2"><Check className="size-4 text-emerald-600" /> {OUTILS[r.outil]}</CardTitle>
        <CardDescription>Brouillon de réponse : aucun email n’est envoyé.</CardDescription>
      </CardHeader>
      <CardContent className="space-y-3">
        {r.ticket && <p className="text-sm">Ticket créé : <Badge variant="outline">{r.ticket}</Badge></p>}
        {r.attestation && <LiensPdf id={r.attestation} />}
        {intent === 'attestation' && !r.attestation && (
          <p className="rounded-lg border border-amber-500/40 bg-amber-500/10 p-3 text-sm">
            <strong>Aucune attestation n’a été créée.</strong> Il faut un nom complet et un CNE dans l’email, correspondant à un étudiant inscrit.{' '}
            <Link className="underline" to="/attestations">Voir les conditions et préparer une demande</Link>
          </p>
        )}
        <div className="rounded-lg border bg-muted/40 p-3 text-sm">
          <p className="mb-2 font-medium">{r.reponse.objet}</p>
          <p className="break-words whitespace-pre-wrap">{r.reponse.corps}</p>
        </div>
      </CardContent>
    </Card>
  )
}
