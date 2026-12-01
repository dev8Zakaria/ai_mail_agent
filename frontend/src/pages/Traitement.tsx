import { useRef, useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { FileUp, Inbox, Loader2, RotateCcw, Send } from 'lucide-react'
import { useLocation } from 'react-router-dom'
import { toast } from 'sonner'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Textarea } from '@/components/ui/textarea'
import { AnalyseCard, EmailSurligne, Etapes, PropositionCard, ResultatCard } from '@/components/RunView'
import { extraire, get, lancer, type Analyse, type Etape, type Vue } from '@/lib/api'

const MAX = 8000

export default function Traitement() {
  const qc = useQueryClient()
  const [email, setEmail] = useState<string>(useLocation().state?.email ?? '')
  const [envoye, setEnvoye] = useState<string | null>(null)
  const [actif, setActif] = useState(false)
  const [analyse, setAnalyse] = useState<Analyse | null>(null)
  const [etapes, setEtapes] = useState<Etape[]>([])
  const [vue, setVue] = useState<Vue | null>(null)
  const fichier = useRef<HTMLInputElement>(null)
  const ex = useQuery({ queryKey: ['exemples'], queryFn: () => get<{ titre: string; email: string }[]>('/exemples') })

  const reset = () => { setEnvoye(null); setAnalyse(null); setEtapes([]); setVue(null) }
  const maj = (v: Vue) => { setVue(v); setEtapes(v.etapes); if (v.analyse) setAnalyse(v.analyse) }

  async function go() {
    const t = email.trim()
    reset(); setEnvoye(t); setActif(true)
    try {
      await lancer(t, { analyse: setAnalyse, etape: (e) => setEtapes((l) => [...l, e]), fin: maj })
    } catch (e) {
      toast.error((e as Error).message)
    } finally {
      setActif(false)
      qc.invalidateQueries({ queryKey: ['runs'] })
    }
  }

  async function importer(f?: File) {
    if (!f) return
    try { setEmail((await extraire(f)).texte) } catch (e) { toast.error((e as Error).message) }
    if (fichier.current) fichier.current.value = ''
  }

  return (
    <div className="grid items-start gap-4 lg:grid-cols-2">
      <div className="min-w-0 space-y-4">
        <Card>
          <CardHeader><CardTitle>Email reçu</CardTitle></CardHeader>
          <CardContent className="space-y-3">
            {envoye ? <EmailSurligne texte={envoye} analyse={analyse} /> : (
              <>
                <Select value="" onValueChange={(v) => setEmail(ex.data?.[Number(v)].email ?? '')}>
                  <SelectTrigger className="w-full" aria-label="Choisir un exemple"><SelectValue placeholder="Choisir un exemple…" /></SelectTrigger>
                  <SelectContent>{ex.data?.map((x, i) => <SelectItem key={i} value={String(i)}>{x.titre}</SelectItem>)}</SelectContent>
                </Select>
                <Textarea aria-label="Contenu de l’email" className="min-h-56" maxLength={MAX} placeholder="Collez l’email d’un étudiant fictif…" value={email} onChange={(e) => setEmail(e.target.value)} />
              </>
            )}
            <div className="flex flex-wrap justify-between gap-2">
              {envoye ? <Button variant="outline" disabled={actif} onClick={reset}><RotateCcw /> Nouvel email</Button> : (
                <>
                  <input ref={fichier} type="file" accept=".pdf,.txt" hidden onChange={(e) => importer(e.target.files?.[0])} />
                  <Button variant="outline" onClick={() => fichier.current?.click()}><FileUp /> Importer PDF / TXT</Button>
                  <Button disabled={actif || email.trim().length < 3} onClick={go}><Send /> Analyser</Button>
                </>
              )}
              {actif && <Loader2 className="size-5 animate-spin text-muted-foreground" />}
            </div>
          </CardContent>
        </Card>
        {analyse && <AnalyseCard a={analyse} runId={vue?.run_id} />}
      </div>
      <div className="min-w-0 space-y-4">
        {envoye ? <Etapes etapes={etapes} actif={actif} /> : (
          <div className="grid min-h-64 place-items-center rounded-xl border border-dashed p-8 text-center text-sm text-muted-foreground">
            <div><Inbox className="mx-auto mb-3 size-8 opacity-50" />L’analyse, les étapes et la proposition de l’agent apparaîtront ici.</div>
          </div>
        )}
        {vue?.statut === 'attente' && vue.proposition && <PropositionCard key={vue.run_id} p={vue.proposition} runId={vue.run_id} onDone={maj} />}
        {vue?.resultat && <ResultatCard r={vue.resultat} intent={analyse?.intent} />}
      </div>
    </div>
  )
}
