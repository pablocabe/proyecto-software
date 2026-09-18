# Setup del entorno — `admin`

Versiones de la cátedra:


| Herramienta | Versión    |
| ----------- | ---------- |
| Python      | **3.14.4** |
| Poetry      | **2.4.1**  |


Este directorio es el proyecto Flask (tiene el `pyproject.toml`). No hace falta `poetry new` ni volver a agregar Flask a mano: con `poetry install` se reinstalan las dependencias del lock.

---

## Linux (Mint / Ubuntu)

### 1. Python 3.14.4 (pyenv)

```bash
sudo apt update
sudo apt install -y build-essential libssl-dev zlib1g-dev \
  libbz2-dev libreadline-dev libsqlite3-dev curl git \
  libncursesw5-dev xz-utils tk-dev libxml2-dev libxmlsec1-dev \
  libffi-dev liblzma-dev

curl -fsSL https://pyenv.run | bash
```

Agregar al `~/.zshrc` o `~/.bashrc`:

```bash
export PYENV_ROOT="$HOME/.pyenv"
[[ -d $PYENV_ROOT/bin ]] && export PATH="$PYENV_ROOT/bin:$PATH"
eval "$(pyenv init -)"
```

```bash
source ~/.zshrc   # o ~/.bashrc
pyenv install 3.14.4
pyenv global 3.14.4
python --version  # → 3.14.4
```



### 2. Poetry 2.4.1 (ya tenemos 2.4.3 pero no es la que pidió la cátedra)

```bash
curl -sSL https://install.python-poetry.org | python3 - --version 2.4.1
```

Si hace falta, agregar `~/.local/bin` al PATH (como indica el instalador) y reiniciar la terminal:

```bash
poetry --version  # → 2.4.1
```



### 3. Entorno del proyecto

```bash
cd admin   # desde la raíz del repo (code/)
poetry env use ~/.pyenv/versions/3.14.4/bin/python
poetry install
poetry run python --version  # → 3.14.4
```

Si ya tenías un venv viejo (otra versión de Python) por la actividad anterior:

```bash
poetry env remove --all
poetry env use ~/.pyenv/versions/3.14.4/bin/python
poetry install
```

---



## Windows

Usar **PowerShell**.

### 1. Python 3.14.4

1. Descargar el instalador 64-bit: [Python 3.14.4](https://www.python.org/downloads/release/python-3144/).
2. Marcar **Add python.exe to PATH**.
3. Cerrar y abrir PowerShell:

```powershell
py -3.14 --version  # → 3.14.4
```



### 2. Poetry 2.4.1

```powershell
(Invoke-WebRequest -Uri https://install.python-poetry.org -UseBasicParsing).Content | py - --version 2.4.1
```

Agregar Poetry al PATH de usuario y a la sesión actual:

```powershell
[Environment]::SetEnvironmentVariable("Path", $env:Path + ";$env:APPDATA\Python\Scripts", "User")
$env:Path += ";$env:APPDATA\Python\Scripts"
poetry --version  # → 2.4.1
```

Si `py` no existe, usar `python` en lugar de `py` en el instalador.

### 3. Entorno del proyecto

```powershell
cd admin   # desde la raíz del repo (code/)
poetry env use py -3.14
poetry install
poetry run python --version  # → 3.14.4
```

Si `poetry env use py -3.14` falla, usar la ruta completa del `python.exe` de 3.14.4 (suele estar bajo `%LOCALAPPDATA%\Programs\Python\Python314\`).

---



## Pararse en admin y comprobar que quedó bien

```bash
poetry --version              # 2.4.1
poetry run python --version   # 3.14.4
poetry env info
```

Correr la app (desarrollo):

```bash
poetry run flask --app src.web:create_app run --debug
```

---



## Notas

- Python y Poetry se instalan **una vez por máquina**. El `git pull` no los trae.
- Después de clonar o actualizar el repo: `cd admin` → `poetry install`.
- No hace falta `poetry add flask` ni `poetry new`: eso ya está en el proyecto.

