import { CommonModule, DatePipe, DecimalPipe } from '@angular/common';
import { Component, Input } from '@angular/core';
import { Auditoria } from './audit.model';

interface Recomendacion {
  nivel: 'red' | 'yellow' | 'green';
  titulo: string;
  detalle: string;
}

@Component({
  selector: 'app-audit-dashboard',
  standalone: true,
  imports: [CommonModule, DatePipe, DecimalPipe],
  templateUrl: './audit-dashboard.component.html'
})
export class AuditDashboardComponent {
  @Input({ required: true }) audit!: Auditoria;

  get cobertura(): number | null {
    const total = this.audit.semantica.requeridas.length;
    return total > 0 ? this.audit.semantica.presentes.length / total * 100 : null;
  }

  get recomendaciones(): Recomendacion[] {
    const resultado: Recomendacion[] = [];
    const semantica = this.audit.semantica;
    const diseno = this.audit.diseno;

    for (const tipo of semantica.faltantes) {
      resultado.push({
        nivel: 'red',
        titulo: `Agregar ${this.nombreEntidad(tipo)}`,
        detalle: `La ontología de ${this.nombreTematica} requiere esta entidad. Publícala como dato estructurado en la página.`
      });
    }
    for (const error of semantica.errores) {
      resultado.push({ nivel: 'red', titulo: 'Corregir metadatos', detalle: error });
    }
    if (diseno.clasificacion !== 'Apropiado') {
      resultado.push({
        nivel: 'yellow',
        titulo: 'Revisar la adecuación visual',
        detalle: `La inferencia difusa clasificó el diseño como ${diseno.clasificacion.toLowerCase()}. Revisa los colores y tipografías frente a las referencias de la temática.`
      });
    }
    for (const aviso of diseno.avisos) {
      resultado.push({ nivel: 'yellow', titulo: 'Revisar análisis de estilos', detalle: aviso });
    }
    if (resultado.length === 0) {
      resultado.push({
        nivel: 'green',
        titulo: 'Sin ajustes detectados',
        detalle: 'Las entidades requeridas están presentes y el diseño fue clasificado como apropiado.'
      });
    }
    return resultado;
  }

  get nombreTematica(): string {
    return this.audit.tematica === 'salud' ? 'salud' : 'educación universitaria';
  }

  get semanticaCompleta(): boolean {
    return this.audit.semantica.cumple;
  }

  get disenoApropiado(): boolean {
    return this.audit.diseno.clasificacion === 'Apropiado' && this.audit.diseno.completo;
  }

  get estadoClase(): 'good' | 'warn' | 'bad' {
    if (this.audit.result.status === 'Cumple') return 'good';
    if (this.audit.result.status === 'Parcial') return 'warn';
    return 'bad';
  }

  get enlacePagina(): string {
    try {
      const url = new URL(this.audit.site);
      return url.hostname === 'frontend' ? `${url.pathname}${url.search}${url.hash}` : url.href;
    } catch {
      return this.audit.site;
    }
  }

  nombreEntidad(valor: string): string {
    return valor.split(/[/#]/).pop() || valor;
  }

  hostname(url: string): string {
    try {
      return new URL(url).hostname;
    } catch {
      return url;
    }
  }
}
