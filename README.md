# 🐱 Gatitos Saltarines

Plataformero cooperativo en pixel art para **1 a 4 jugadores locales**, hecho en Python con pygame-ce.
Recoge todos los pescados de cada nivel, salta sobre los ratones, rebota en los ovillos y lleva a todos los gatitos a la puerta.

Todo (sprites, música chiptune y efectos de sonido) se genera por código: no hay archivos de recursos.

## Características

- 10 niveles con ambientes de día, atardecer y noche
- Multijugador local de 1 a 4 jugadores (teclado y mandos)
- Los gatitos pueden pararse sobre la cabeza de otro para llegar más alto
- Música de fondo generada por código (4 canciones) y control de volumen de música y efectos
- Progreso y volumen guardados entre partidas

## Controles

| Jugador | Gatito | Moverse | Saltar |
|---|---|---|---|
| J1 | Naranjita | A / D | W |
| J2 | Nube | ← / → | ↑ |
| J3 | Sombra | J / L | I |
| J4 | Copito | Num 4 / Num 6 | Num 8 |

- **Mandos:** el mando N controla al jugador N (stick o cruceta + botón A)
- **ESC:** pausa (con volumen de música y efectos)
- **R:** reiniciar nivel · **M:** silenciar · **F11:** pantalla completa

## Jugar desde el código

```
pip install pygame-ce
python gatitos.py
```

## Crear el .exe (Windows)

Ejecuta `build.bat`. El ejecutable queda en `dist\GatitosSaltarines.exe`.
