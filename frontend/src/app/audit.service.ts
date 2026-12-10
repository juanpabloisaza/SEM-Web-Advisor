import { HttpClient } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { Observable } from 'rxjs';
import { Auditoria, RespuestaHistorial, SolicitudAuditoria } from './audit.model';

@Injectable({ providedIn: 'root' })
export class AuditService {
  private readonly http = inject(HttpClient);

  auditar(solicitud: SolicitudAuditoria): Observable<Auditoria> {
    return this.http.post<Auditoria>('/api/auditar', solicitud);
  }

  historial(limit = 30): Observable<RespuestaHistorial> {
    return this.http.get<RespuestaHistorial>('/api/auditorias', {
      params: { limit: String(limit) }
    });
  }

  detalle(id: string): Observable<Auditoria> {
    return this.http.get<Auditoria>(`/api/auditorias/${encodeURIComponent(id)}`);
  }

  salud(): Observable<unknown> {
    return this.http.get<unknown>('/api/salud');
  }
}
