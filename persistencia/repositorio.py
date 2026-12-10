"""Persistencia obligatoria en MongoDB. No se simula éxito guardando en memoria."""
import os
from pymongo import MongoClient
from persistencia.reglas import validar_regla
from ontologia.consultas import validar_regla_ontologia

class Repositorio:
    def __init__(self, uri=None, base=None):
        self.cliente = MongoClient(uri or os.getenv("MONGO_URI", "mongodb://localhost:27017"),
                                   serverSelectionTimeoutMS=3000)
        self.base = self.cliente[base or os.getenv("MONGO_DB", "sem_web_advisor")]
        self.reglas = self.base["ReglasTematicas"]
        self.auditorias = self.base["Auditorias"]

    def verificar(self):
        self.cliente.admin.command("ping")
        self.auditorias.create_index("fecha")
        self.auditorias.create_index("conversacion", unique=True)

    def obtener_regla(self, tematica):
        regla = self.reglas.find_one({"tematica": tematica}, {"_id": 0})
        if regla is None:
            raise ValueError("Temática no disponible")
        validar_regla(regla)
        validar_regla_ontologia(regla)
        return regla

    def guardar(self, documento):
        self.auditorias.insert_one(documento.copy())
        return documento["id"]

    def obtener(self, id_auditoria):
        return self.auditorias.find_one({"id": id_auditoria}, {"_id": 0})

    def listar(self, limit=20):
        auditorias = list(self.auditorias.find({}, {"_id": 0})
                           .sort([("fecha", -1), ("id", -1)]).limit(limit))
        return {"auditorias": auditorias,
                "total": self.auditorias.count_documents({}), "limit": limit}

    def cerrar(self):
        self.cliente.close()
