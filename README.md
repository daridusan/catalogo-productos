# Cliente de catálogo simulado

La base implementa el listado. `A.diff` agrega la consulta por identificador. `B.diff` se aplica encima de A y mueve el armado de URLs a `urls.py`.

Desde esta carpeta, con Python 3.10 o posterior y Git en el PATH, ejecutá:

```powershell
python pruebas.py -v
```

Las pruebas copian la base a un directorio temporal y aplican ambos parches en orden. El transporte guarda el método, la URL, las cabeceras y el cuerpo en memoria y devuelve una respuesta fija.
