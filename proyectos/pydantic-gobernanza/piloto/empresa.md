# Empresa ficticia: MercaDemo Sur SpA

> **Ficticia.** No representa a ninguna empresa real. Nombres, RUT, correos y teléfonos son sintéticos.

| Atributo | Valor |
|---|---|
| Rubro | Retail multicanal (tiendas y comercio electrónico) |
| País | Chile; clientes de CL, PE y AR por despacho internacional |
| Programa | Club de clientes con puntos |
| Pipeline actual | Script pandas en 3 etapas: cargar, preparar y exportar a marketing y analítica |
| Restricción del piloto | **No quiere reescribir el pipeline.** Acepta solo una capa adicional. |

## Problemas que se observan en el pipeline legado (intencionales)

1. La exportación a marketing **no filtra por consentimiento**: envía a todos.
2. La exportación a analítica incluye el **RUT**, que la finalidad no necesita.
3. Marketing recibe **nombre y teléfono**, aunque la campaña es solo por correo.
4. No hay **control de edad**: entran menores de 18.
5. No queda **evidencia** de qué se envió, con qué regla y bajo qué versión de la política.
