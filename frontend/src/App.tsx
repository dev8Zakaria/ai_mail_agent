import { lazy, Suspense, useEffect, useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { ChartColumn, FileText, GraduationCap, History, MailOpen, Moon, Sun, Ticket } from 'lucide-react'
import { NavLink, Route, Routes, useLocation } from 'react-router-dom'
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import {
  Sidebar, SidebarContent, SidebarFooter, SidebarGroup, SidebarGroupContent, SidebarHeader, SidebarInset,
  SidebarMenu, SidebarMenuButton, SidebarMenuItem, SidebarProvider, SidebarTrigger,
} from '@/components/ui/sidebar'
import { Skeleton } from '@/components/ui/skeleton'
import { get, type Sante } from '@/lib/api'
import { FOURNISSEURS } from '@/lib/libelles'
import Attestations from '@/pages/Attestations'
import Historique from '@/pages/Historique'
import Tickets from '@/pages/Tickets'
import Traitement from '@/pages/Traitement'

// Chargée à la demande : Recharts est volumineux.
const Evaluation = lazy(() => import('@/pages/Evaluation'))

const PAGES = [
  { url: '/', titre: 'Traitement', icone: MailOpen }, { url: '/attestations', titre: 'Attestations', icone: FileText }, { url: '/tickets', titre: 'Tickets', icone: Ticket },
  { url: '/historique', titre: 'Historique', icone: History }, { url: '/evaluation', titre: 'Évaluation', icone: ChartColumn },
]

function lireTheme() {
  try { return localStorage.getItem('theme') === 'dark' } catch { return false }
}

export default function App() {
  const { pathname } = useLocation()
  const [sombre, setSombre] = useState(lireTheme)
  useEffect(() => {
    document.documentElement.classList.toggle('dark', sombre)
    try { localStorage.setItem('theme', sombre ? 'dark' : 'light') } catch { /* stockage indisponible */ }
  }, [sombre])
  const s = useQuery({ queryKey: ['health'], queryFn: () => get<Sante>('/health'), retry: 1, refetchInterval: 15000 })
  return (
    <SidebarProvider>
      <Sidebar>
        <SidebarHeader>
          <div className="flex items-center gap-2 px-2 py-1.5">
            <span className="grid size-8 place-items-center rounded-lg bg-primary text-primary-foreground"><GraduationCap className="size-4" /></span>
            <div className="leading-tight"><p className="text-sm font-semibold">Agent Scolarité</p><p className="text-xs text-muted-foreground">NLP + agent IA</p></div>
          </div>
        </SidebarHeader>
        <SidebarContent>
          <SidebarGroup><SidebarGroupContent><SidebarMenu>
            {PAGES.map((p) => (
              <SidebarMenuItem key={p.url}>
                <SidebarMenuButton asChild isActive={pathname === p.url}><NavLink to={p.url}><p.icone /> <span>{p.titre}</span></NavLink></SidebarMenuButton>
              </SidebarMenuItem>
            ))}
          </SidebarMenu></SidebarGroupContent></SidebarGroup>
        </SidebarContent>
        <SidebarFooter>
          <div className="flex flex-wrap gap-1 p-2">{s.data?.fournisseurs.map((f) => <Badge key={f} variant="outline">{FOURNISSEURS[f]}</Badge>)}</div>
        </SidebarFooter>
      </Sidebar>
      <SidebarInset className="min-w-0">
        <header className="flex h-14 items-center gap-3 border-b px-4">
          <SidebarTrigger />
          <h1 className="font-medium">{PAGES.find((p) => p.url === pathname)?.titre}</h1>
          <Button className="ml-auto" variant="ghost" size="icon" aria-label="Changer de thème" onClick={() => setSombre(!sombre)}>{sombre ? <Sun /> : <Moon />}</Button>
        </header>
        <div className="space-y-4 p-4 md:p-6">
          {s.isError && <Alert variant="destructive"><AlertTitle>Serveur Python injoignable</AlertTitle><AlertDescription>Démarrez le backend sur le port 8000.</AlertDescription></Alert>}
          {s.data?.demo && <Alert><AlertTitle>Mode démo</AlertTitle><AlertDescription>Aucune clé API : les décisions de l’agent sont simulées par des règles. L’analyse NLP est réelle.</AlertDescription></Alert>}
          <Routes>
            <Route path="/" element={<Traitement />} />
            <Route path="/attestations" element={<Attestations />} />
            <Route path="/tickets" element={<Tickets />} />
            <Route path="/historique" element={<Historique />} />
            <Route path="/evaluation" element={<Suspense fallback={<Skeleton className="h-96" />}><Evaluation /></Suspense>} />
          </Routes>
        </div>
      </SidebarInset>
    </SidebarProvider>
  )
}
