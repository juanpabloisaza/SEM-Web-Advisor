export type Tematica = 'salud' | 'educacion';
export type Estado = 'Cumple' | 'Requiere ajustes' | 'Parcial';
export type Prioridad = 'Alta' | 'Media' | 'Baja';
export type Clasificacion = 'Inadecuado' | 'Aceptable' | 'Apropiado';

export interface SolicitudAuditoria {
  url: string;
  tematica: Tematica;
}

export interface EntidadSemantica {
  tipo: string;
  fuente: string;
}

export interface AnalisisSemantico {
  entidades: EntidadSemantica[];
  open_graph: Record<string, string>;
  errores: string[];
  tematica: string;
  requeridas: string[];
  presentes: string[];
  faltantes: string[];
  cumple: boolean;
  ontologia: string;
}

export interface ReglaActivada {
  color: string;
  tipografia: string;
  salida: Clasificacion;
  fuerza: number;
}

export interface ColorDetectado {
  hex: string;
  frecuencia: number;
  afinidad: number;
}

export interface TipografiaDetectada {
  familia: string;
  frecuencia: number;
  permitida: boolean;
}

export interface AnalisisDiseno {
  puntaje: number;
  clasificacion: Clasificacion;
  entradas: {
    afinidad_color: number;
    afinidad_tipografica: number;
  };
  reglas_activadas: ReglaActivada[];
  metodo: string;
  colores: ColorDetectado[];
  tipografias: TipografiaDetectada[];
  avisos: string[];
  completo: boolean;
  paleta_referencia: string[];
  tipografias_referencia: string[];
}

export interface Auditoria {
  '@id': string;
  '@type': string[];
  id: string;
  conversacion: string;
  fecha: string;
  site: string;
  url_solicitada: string;
  tematica: Tematica;
  result: {
    status: Estado;
    priority: Prioridad;
    tags: string[];
  };
  semantica: AnalisisSemantico;
  diseno: AnalisisDiseno;
  regla: Record<string, unknown>;
  mensajes_acl: Record<string, unknown>[];
}

export interface RespuestaHistorial {
  auditorias: Auditoria[];
  total: number;
  limit: number;
}
