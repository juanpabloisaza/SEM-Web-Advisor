import { CommonModule } from '@angular/common';
import { Component, EventEmitter, Input, Output } from '@angular/core';
import { SolicitudAuditoria, Tematica } from './audit.model';

@Component({
  selector: 'app-audit-form',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './audit-form.component.html'
})
export class AuditFormComponent {
  @Input() busy = false;
  @Output() readonly audit = new EventEmitter<SolicitudAuditoria>();

  url = '';
  tematica: Tematica = 'salud';
  validation = '';

  setUrl(event: Event): void {
    this.url = (event.target as HTMLInputElement).value;
    this.validation = '';
  }

  setTematica(event: Event): void {
    this.tematica = (event.target as HTMLSelectElement).value as Tematica;
  }

  example(kind: 'bien' | 'mal'): void {
    this.url = `http://frontend/demo/salud-${kind}.html`;
    this.tematica = 'salud';
    this.validation = '';
  }

  submit(): void {
    const url = this.url.trim();
    try {
      const parsed = new URL(url);
      if (!['http:', 'https:'].includes(parsed.protocol) || !parsed.hostname) {
        throw new Error('Protocolo no permitido');
      }
    } catch {
      this.validation = 'Escribe una URL completa que comience por http:// o https://.';
      return;
    }

    this.validation = '';
    this.audit.emit({ url, tematica: this.tematica });
  }
}
