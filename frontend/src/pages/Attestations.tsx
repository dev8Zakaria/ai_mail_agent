import { useQuery } from '@tanstack/react-query'
import { FileText } from 'lucide-react'
import { useNavigate } from 'react-router-dom'
import { LiensPdf } from '@/components/RunView'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { get, type Attestation, type Etudiant } from '@/lib/api'
import { CHOIX, dateHeure } from '@/lib/libelles'

export default function Attestations() {
  const nav = useNavigate()
  const q = useQuery({ queryKey: ['attestations'], queryFn: () => get<Attestation[]>('/attestations') })
  const e = useQuery({ queryKey: ['etudiants'], queryFn: () => get<Etudiant[]>('/etudiants') })
  const preparer = (x: Etudiant, type: string) =>
    nav('/', { state: { email: `Bonjour, je suis ${x.nom}, CNE ${x.cne}. Je souhaite recevoir une attestation de ${type}. Merci.` } })
  return (
    <div className="space-y-4">
      <Card>
        <CardHeader><CardTitle>Attestations créées</CardTitle><CardDescription>Chaque PDF est créé après votre approbation.</CardDescription></CardHeader>
        <CardContent>
          {q.isPending ? <Skeleton className="h-24" /> : q.isError ? <p className="text-sm text-destructive">{q.error.message}</p>
            : !q.data.length ? (
              <p className="py-8 text-center text-sm text-muted-foreground">
                <FileText className="mx-auto mb-2 size-7 opacity-50" />Aucune attestation. Choisissez un étudiant ci-dessous pour préparer une demande.
              </p>
            ) : (
              <Table>
                <TableHeader><TableRow><TableHead>Référence</TableHead><TableHead>Étudiant</TableHead><TableHead>Type</TableHead><TableHead>Créée</TableHead><TableHead>Document</TableHead></TableRow></TableHeader>
                <TableBody>
                  {q.data.map((a) => (
                    <TableRow key={a.id}>
                      <TableCell className="font-medium">{a.id}</TableCell>
                      <TableCell>{a.nom}<p className="text-xs text-muted-foreground">{a.cne}</p></TableCell>
                      <TableCell><Badge variant="outline">{CHOIX.cert_type[a.type]}</Badge></TableCell>
                      <TableCell>{dateHeure(a.cree)}</TableCell>
                      <TableCell><LiensPdf id={a.id} /></TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            )}
        </CardContent>
      </Card>
      <Card>
        <CardHeader>
          <CardTitle>Préparer une demande</CardTitle>
          <CardDescription>
            L’email doit contenir le nom complet et le CNE. L’étudiant doit être inscrit ; pour une attestation de réussite, son année doit être validée.
            Choisissez un type, puis cliquez sur « Analyser » et « Approuver ».
          </CardDescription>
        </CardHeader>
        <CardContent>
          {e.isPending ? <Skeleton className="h-40" /> : e.isError ? <p className="text-sm text-destructive">{e.error.message}</p> : (
            <Table>
              <TableHeader><TableRow><TableHead>Étudiant fictif</TableHead><TableHead>Formation</TableHead><TableHead>Situation</TableHead><TableHead>Demande</TableHead></TableRow></TableHeader>
              <TableBody>
                {e.data.map((x) => (
                  <TableRow key={x.cne}>
                    <TableCell className="font-medium">{x.nom}<p className="text-xs font-normal text-muted-foreground">{x.cne}</p></TableCell>
                    <TableCell>{x.filiere}<p className="text-xs text-muted-foreground">{x.niveau}</p></TableCell>
                    <TableCell className="space-x-1">
                      <Badge variant={x.statut === 'inscrit' ? 'secondary' : 'destructive'}>{x.statut === 'inscrit' ? 'Inscription active' : 'Inscription suspendue'}</Badge>
                      <Badge variant="outline">{x.valide ? 'Année validée' : 'Année non validée'}</Badge>
                    </TableCell>
                    <TableCell className="space-x-2">
                      <Button size="sm" variant="outline" onClick={() => preparer(x, 'scolarité')}>Scolarité</Button>
                      <Button size="sm" variant="outline" onClick={() => preparer(x, 'réussite')}>Réussite</Button>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
        </CardContent>
      </Card>
    </div>
  )
}
