import { useQuery } from '@tanstack/react-query'
import { Bar, BarChart, CartesianGrid, XAxis, YAxis } from 'recharts'
import { Badge } from '@/components/ui/badge'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { ChartContainer, ChartLegend, ChartLegendContent, ChartTooltip, ChartTooltipContent, type ChartConfig } from '@/components/ui/chart'
import { Skeleton } from '@/components/ui/skeleton'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { get, type Evaluation as Ev } from '@/lib/api'
import { FOURNISSEURS, INTENTS, OUTILS, pct } from '@/lib/libelles'

const NOMS: Record<string, string> = { tfidf: 'TF-IDF', embeddings: 'Embeddings' }
const config = {
  tfidf: { label: 'TF-IDF', theme: { light: '#94a3b8', dark: '#64748b' } },
  embeddings: { label: 'Embeddings', theme: { light: '#2563eb', dark: '#60a5fa' } },
} satisfies ChartConfig

export default function Evaluation() {
  const q = useQuery({ queryKey: ['evaluation'], queryFn: () => get<Ev>('/evaluation') })
  if (q.isPending) return <Skeleton className="h-96" />
  if (q.isError) return <p className="text-sm text-destructive">{q.error.message}</p>
  const c = q.data.classification
  const best = c.modeles[c.modele_retenu]
  const f1 = c.intents.map((i, k) => ({ intent: INTENTS[i], ...Object.fromEntries(Object.entries(c.modeles).map(([n, m]) => [n, Number(m.par_intention[k].f1.toFixed(3))])) }))
  const max = Math.max(...best.confusion.flat())
  const sc = Object.entries(q.data.scenarios)
  return (
    <div className="space-y-4">
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {Object.entries(c.modeles).map(([n, m]) => (
          <Card key={n}><CardHeader>
            <CardDescription>Macro-F1 · {NOMS[n]}</CardDescription>
            <CardTitle className="text-2xl tabular-nums">{m.macro_f1.toFixed(3)}</CardTitle>
            {n === c.modele_retenu && <Badge className="w-fit">Modèle retenu</Badge>}
          </CardHeader></Card>
        ))}
        <Card><CardHeader><CardDescription>Emails d’évaluation</CardDescription><CardTitle className="text-2xl">{c.nb_emails}</CardTitle></CardHeader></Card>
        <Card><CardHeader><CardDescription>Corrections utilisées</CardDescription><CardTitle className="text-2xl">{c.nb_corrections}</CardTitle></CardHeader></Card>
      </div>
      <div className="grid items-start gap-4 xl:grid-cols-2">
        <Card className="min-w-0">
          <CardHeader><CardTitle>F1 par intention</CardTitle><CardDescription>Validation croisée à 5 plis.</CardDescription></CardHeader>
          <CardContent>
            <ChartContainer config={config} className="h-72 w-full">
              <BarChart data={f1}>
                <CartesianGrid vertical={false} />
                <XAxis dataKey="intent" tickLine={false} axisLine={false} fontSize={11} />
                <YAxis domain={[0, 1]} tickLine={false} axisLine={false} width={32} />
                <ChartTooltip content={<ChartTooltipContent />} />
                <ChartLegend content={<ChartLegendContent />} />
                {Object.keys(c.modeles).map((n) => <Bar key={n} dataKey={n} fill={`var(--color-${n})`} radius={4} isAnimationActive={false} />)}
              </BarChart>
            </ChartContainer>
          </CardContent>
        </Card>
        <Card className="min-w-0">
          <CardHeader><CardTitle>Matrice de confusion</CardTitle><CardDescription>{NOMS[c.modele_retenu]} · lignes : réel, colonnes : prédit.</CardDescription></CardHeader>
          <CardContent className="overflow-x-auto">
            <table className="w-full border-separate border-spacing-1 text-center text-xs">
              <thead><tr><th />{c.intents.map((i) => <th key={i} scope="col" className="p-1 font-normal text-muted-foreground">{INTENTS[i]}</th>)}</tr></thead>
              <tbody>{best.confusion.map((l, i) => (
                <tr key={i}><th scope="row" className="pr-2 text-right font-normal text-muted-foreground">{INTENTS[c.intents[i]]}</th>
                  {l.map((v, j) => <td key={j} className="h-9 rounded tabular-nums" style={{ background: `color-mix(in oklab, #2563eb ${Math.round((v / max) * 45)}%, var(--muted))` }}>{v}</td>)}
                </tr>))}</tbody>
            </table>
          </CardContent>
        </Card>
      </div>
      <Card>
        <CardHeader><CardTitle>Extraction d’entités</CardTitle><CardDescription>Jeu construit avec des gabarits : ces scores surestiment les performances sur de vrais emails.</CardDescription></CardHeader>
        <CardContent>
          <Table>
            <TableHeader><TableRow><TableHead>Entité</TableHead><TableHead>Exactitude</TableHead><TableHead>Précision</TableHead><TableHead>Rappel</TableHead></TableRow></TableHeader>
            <TableBody>{Object.entries(c.entites).map(([k, v]) => <TableRow key={k}><TableCell className="uppercase">{k}</TableCell><TableCell>{pct(v.exactitude)}</TableCell><TableCell>{pct(v.precision)}</TableCell><TableCell>{pct(v.rappel)}</TableCell></TableRow>)}</TableBody>
          </Table>
        </CardContent>
      </Card>
      <Card>
        <CardHeader><CardTitle>Scénarios complets</CardTitle><CardDescription>20 scénarios : outil proposé et arguments attendus. Le mode démo suit des règles et ne mesure aucun LLM.</CardDescription></CardHeader>
        <CardContent className="space-y-6">
          {!sc.length && <p className="text-sm text-muted-foreground">Aucun résultat. Lancez <code>python -m scripts.run_scenarios --provider gemini</code>.</p>}
          {sc.map(([n, s]) => (
            <div key={n} className="space-y-2">
              <div className="flex flex-wrap items-center gap-2"><h3 className="font-medium">{FOURNISSEURS[n]}</h3><Badge>{pct(s.reussite)} réussis</Badge><span className="text-xs text-muted-foreground">{s.duree_moyenne} s en moyenne · {s.date}</span></div>
              <Table>
                <TableHeader><TableRow><TableHead>Scénario</TableHead><TableHead>Attendu</TableHead><TableHead>Obtenu</TableHead><TableHead>Résultat</TableHead></TableRow></TableHeader>
                <TableBody>{s.details.map((d) => (
                  <TableRow key={d.titre}><TableCell>{d.titre}</TableCell><TableCell>{OUTILS[d.attendu]}</TableCell><TableCell>{d.obtenu ? OUTILS[d.obtenu] : d.erreur ?? 'Aucun'}</TableCell>
                    <TableCell><Badge variant={d.ok ? 'secondary' : 'destructive'}>{d.ok ? 'Réussi' : 'Échec'}</Badge></TableCell></TableRow>))}</TableBody>
              </Table>
            </div>
          ))}
        </CardContent>
      </Card>
    </div>
  )
}
