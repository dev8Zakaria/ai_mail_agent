import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { ArrowLeft, Loader2, RefreshCw } from 'lucide-react'
import { toast } from 'sonner'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { AnalyseCard, EmailSurligne, Etapes, PropositionCard, ResultatCard } from '@/components/RunView'
import { envoyer, get, type Evaluation, type RunDetail, type RunResume } from '@/lib/api'
import { dateHeure, INTENTS, pct, STATUTS } from '@/lib/libelles'

function Detail({ id, retour }: { id: string; retour: () => void }) {
  const qc = useQueryClient()
  const q = useQuery({ queryKey: ['run', id], queryFn: () => get<RunDetail>(`/runs/${id}`) })
  if (q.isPending) return <Skeleton className="h-64" />
  if (q.isError) return <p className="text-sm text-destructive">{q.error.message}</p>
  const v = q.data.data
  return (
    <div className="space-y-4">
      <Button variant="ghost" onClick={retour}><ArrowLeft /> Retour à l’historique</Button>
      <div className="grid items-start gap-4 lg:grid-cols-2">
        <div className="min-w-0 space-y-4">
          <Card><CardHeader><CardTitle>{id}</CardTitle></CardHeader><CardContent><EmailSurligne texte={q.data.email} analyse={v.analyse ?? null} /></CardContent></Card>
          {v.analyse && <AnalyseCard key={id} a={v.analyse} runId={id} corrige={q.data.intent_corrige} />}
        </div>
        <div className="min-w-0 space-y-4">
          <Etapes etapes={v.etapes ?? []} />
          {q.data.statut === 'attente' && v.proposition && <PropositionCard key={id} p={v.proposition} runId={id} onDone={() => qc.invalidateQueries()} />}
          {v.resultat && <ResultatCard r={v.resultat} intent={v.analyse?.intent} />}
        </div>
      </div>
    </div>
  )
}

export default function Historique() {
  const qc = useQueryClient()
  const [sel, setSel] = useState<string | null>(null)
  const q = useQuery({ queryKey: ['runs'], queryFn: () => get<RunResume[]>('/runs') })
  const ev = useQuery({ queryKey: ['evaluation'], queryFn: () => get<Evaluation>('/evaluation') })
  const m = useMutation({
    mutationFn: () => envoyer<Evaluation['classification']>('/reentrainer'),
    onSuccess: (r) => { toast.success(`Modèle réentraîné avec ${r.nb_corrections} correction(s) : macro-F1 ${pct(r.modeles[r.modele_retenu].macro_f1)}`); qc.invalidateQueries() },
    onError: (e) => toast.error(e.message),
  })
  if (sel) return <Detail key={sel} id={sel} retour={() => setSel(null)} />
  return (
    <Card>
      <CardHeader>
        <CardTitle>Historique</CardTitle>
        <CardDescription>{ev.data?.corrections_en_attente ?? 0} correction(s) d’intention enregistrée(s).</CardDescription>
        <Button className="w-fit" variant="outline" disabled={m.isPending || !ev.data?.corrections_en_attente} onClick={() => m.mutate()}>
          {m.isPending ? <Loader2 className="animate-spin" /> : <RefreshCw />} Réentraîner le classifieur
        </Button>
      </CardHeader>
      <CardContent>
        {q.isPending ? <Skeleton className="h-40" /> : q.isError ? <p className="text-sm text-destructive">{q.error.message}</p>
          : !q.data.length ? <p className="py-10 text-center text-sm text-muted-foreground">Aucun email traité.</p> : (
            <Table>
              <TableHeader><TableRow><TableHead>Email</TableHead><TableHead>Intention</TableHead><TableHead>Statut</TableHead><TableHead>Date</TableHead><TableHead /></TableRow></TableHeader>
              <TableBody>
                {q.data.map((r) => (
                  <TableRow key={r.id}>
                    <TableCell className="max-w-md whitespace-normal"><p className="line-clamp-2">{r.extrait}</p></TableCell>
                    <TableCell>
                      {r.intent && <Badge variant="outline">{INTENTS[r.intent]}</Badge>}
                      {r.intent_corrige && r.intent_corrige !== r.intent && <Badge className="ml-1">→ {INTENTS[r.intent_corrige]}</Badge>}
                    </TableCell>
                    <TableCell><Badge variant={r.statut === 'erreur' ? 'destructive' : r.statut === 'attente' ? 'default' : 'secondary'}>{STATUTS[r.statut] ?? r.statut}</Badge></TableCell>
                    <TableCell>{dateHeure(r.cree)}</TableCell>
                    <TableCell><Button size="sm" variant="ghost" onClick={() => setSel(r.id)}>Ouvrir</Button></TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
      </CardContent>
    </Card>
  )
}
