import { HttpErrorResponse } from '@angular/common/http';
import { Component, inject, OnInit, signal } from '@angular/core';
import { finalize } from 'rxjs';
import { AuditDashboardComponent } from './audit-dashboard.component';
import { AuditFormComponent } from './audit-form.component';
import { AuditHistoryComponent } from './audit-history.component';
import { Auditoria, SolicitudAuditoria } from './audit.model';
import { AuditService } from './audit.service';

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [AuditFormComponent, AuditHistoryComponent, AuditDashboardComponent],
  templateUrl: './app.component.html'
})
export class AppComponent implements OnInit {
  private readonly service = inject(AuditService);

  readonly auditoria = signal<Auditoria | null>(null);
  readonly historial = signal<Auditoria[]>([]);
  readonly total = signal(0);
  readonly enviando = signal(false);
  readonly cargandoHistorial = signal(false);
  readonly cargandoDetalle = signal(false);
  readonly estadoApi = signal<'comprobando' | 'enlinea' | 'sin-conexion'>('comprobando');
  readonly error = signal('');
  readonly errorHistorial = signal('');

  ngOnInit(): void {
    this.comprobarApi();
    this.cargarHistorial(true);
  }

  comprobarApi(): void {
    this.service.salud().subscribe({
      next: () => this.estadoApi.set('enlinea'),
      error: () => this.estadoApi.set('sin-conexion')
    });
  }

  auditar(solicitud: SolicitudAuditoria): void {
    if (this.enviando()) return;
    this.error.set('');
    this.enviando.set(true);
    this.service.auditar(solicitud).pipe(finalize(() => this.enviando.set(false))).subscribe({
      next: (auditoria) => {
        this.auditoria.set(auditoria);
        this.estadoApi.set('enlinea');
        this.cargarHistorial(false);
      },
      error: (response: HttpErrorResponse) => {
        this.error.set(this.mensajeError(response, 'No fue posible completar la auditoría.'));
        this.comprobarApi();
      }
    });
  }

  cargarHistorial(abrirPrimera = false): void {
    if (this.cargandoHistorial()) return;
    this.cargandoHistorial.set(true);
    this.errorHistorial.set('');
    this.service.historial().pipe(finalize(() => this.cargandoHistorial.set(false))).subscribe({
      next: (respuesta) => {
        this.historial.set(respuesta.auditorias);
        this.total.set(respuesta.total);
        if (abrirPrimera && respuesta.auditorias.length > 0 && !this.auditoria()) {
          this.abrirAuditoria(respuesta.auditorias[0].id);
        }
      },
      error: (response: HttpErrorResponse) => {
        this.errorHistorial.set(this.mensajeError(response, 'No se pudo cargar el historial.'));
      }
    });
  }

  abrirAuditoria(id: string): void {
    if (this.cargandoDetalle() || this.auditoria()?.id === id) return;
    this.error.set('');
    this.cargandoDetalle.set(true);
    this.service.detalle(id).pipe(finalize(() => this.cargandoDetalle.set(false))).subscribe({
      next: (auditoria) => this.auditoria.set(auditoria),
      error: (response: HttpErrorResponse) => this.error.set(this.mensajeError(response, 'No se pudo abrir esta auditoría.'))
    });
  }

  private mensajeError(response: HttpErrorResponse, fallback: string): string {
    const body: unknown = response.error;
    if (typeof body === 'string' && body.trim() && !body.trim().startsWith('<')) return body;
    if (body !== null && typeof body === 'object') {
      const data = body as Record<string, unknown>;
      for (const key of ['mensaje', 'error', 'message']) {
        if (typeof data[key] === 'string' && data[key]) return data[key];
      }
    }
    return response.status === 0 ? 'No hay conexión con el servidor de auditorías.' : fallback;
  }
}
