import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'
import { Badge } from '@/components/ui/badge'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Skeleton } from '@/components/ui/skeleton'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { envoyer, get, type Ticket } from '@/lib/api'
import { CHOIX, dateHeure, STATUTS_TICKET } from '@/lib/libelles'

export default function Tickets() {
  const qc = useQueryClient()
  const q = useQuery({ queryKey: ['tickets'], queryFn: () => get<Ticket[]>('/tickets') })
  const m = useMutation({
    mutationFn: ({ id, statut }: { id: string; statut: string }) => envoyer(`/tickets/${id}`, { statut }, 'PATCH'),
    onSettled: () => qc.invalidateQueries({ queryKey: ['tickets'] }),
    onError: (e) => toast.error(e.message),
  })
  return (
    <Card>
      <CardHeader><CardTitle>Tickets</CardTitle><CardDescription>Demandes transmises aux services après approbation.</CardDescription></CardHeader>
      <CardContent>
        {q.isPending ? <Skeleton className="h-40" /> : q.isError ? <p className="text-sm text-destructive">{q.error.message}</p>
          : !q.data.length ? <p className="py-10 text-center text-sm text-muted-foreground">Aucun ticket pour le moment.</p> : (
            <Table>
              <TableHeader><TableRow><TableHead>Ticket</TableHead><TableHead>Catégorie</TableHead><TableHead>Priorité</TableHead><TableHead>Créé</TableHead><TableHead>Statut</TableHead></TableRow></TableHeader>
              <TableBody>
                {q.data.map((t) => (
                  <TableRow key={t.id}>
                    <TableCell className="max-w-md whitespace-normal"><p className="font-medium">{t.titre}</p><p className="line-clamp-2 text-xs text-muted-foreground">{t.id} · {t.description}</p></TableCell>
                    <TableCell>{CHOIX.category[t.categorie]}</TableCell>
                    <TableCell><Badge variant={t.priorite === 'haute' ? 'destructive' : 'outline'}>{CHOIX.priority[t.priorite]}</Badge></TableCell>
                    <TableCell>{dateHeure(t.cree)}</TableCell>
                    <TableCell>
                      <Select value={t.statut} onValueChange={(statut) => m.mutate({ id: t.id, statut })}>
                        <SelectTrigger size="sm" className="w-28" aria-label={`Statut de ${t.id}`}><SelectValue /></SelectTrigger>
                        <SelectContent>{Object.entries(STATUTS_TICKET).map(([k, v]) => <SelectItem key={k} value={k}>{v}</SelectItem>)}</SelectContent>
                      </Select>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
      </CardContent>
    </Card>
  )
}
