import { CommonModule, DatePipe } from '@angular/common';
import { Component, EventEmitter, Input, Output } from '@angular/core';
import { Auditoria } from './audit.model';

@Component({
  selector: 'app-audit-history',
  standalone: true,
  imports: [CommonModule, DatePipe],
  templateUrl: './audit-history.component.html'
})
export class AuditHistoryComponent {
  @Input() audits: Auditoria[] = [];
  @Input() total = 0;
  @Input() selectedId: string | null = null;
  @Input() loading = false;
  @Input() error = '';
  @Output() readonly selectAudit = new EventEmitter<string>();
  @Output() readonly refresh = new EventEmitter<void>();

  hostname(url: string): string {
    try {
      return new URL(url).hostname;
    } catch {
      return url;
    }
  }
}
