// Mongo ejecuta este archivo automáticamente al crear su volumen por primera vez.
const fs = require("fs");
const base = db.getSiblingDB("sem_web_advisor");
const schema = JSON.parse(fs.readFileSync("/seed/reglas.schema.json", "utf8"));
const reglas = JSON.parse(fs.readFileSync("/seed/reglas.json", "utf8"));
// El contrato completo se valida en Python; Mongo mantiene tipos y unicidad.
base.createCollection("ReglasTematicas", { validator: { $jsonSchema: {
  bsonType: "object",
  required: schema.required,
  properties: {
    tematica: {bsonType: "string"}, nombre: {bsonType: "string"},
    version: {bsonType: ["int", "long", "double"]},
    paleta: {bsonType: "array", minItems: 1, items: {bsonType: "string", pattern: "^#[0-9A-Fa-f]{6}$"}},
    tipografias: {bsonType: "array", minItems: 1, items: {bsonType: "string"}},
    entidadesRequeridas: {bsonType: "array", minItems: 1, items: {bsonType: "string"}},
    umbrales: {bsonType: "object", required: ["colorAceptable", "colorApropiado"]}
  }
}}});
base.ReglasTematicas.createIndex({tematica: 1}, {unique: true});
reglas.forEach(regla => base.ReglasTematicas.updateOne(
  {tematica: regla.tematica}, {$setOnInsert: regla}, {upsert: true}));
base.createCollection("Auditorias");
base.Auditorias.createIndex({conversacion: 1}, {unique: true});
