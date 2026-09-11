# Instalación de Poetry en Windows

Para instalar Poetry en Windows con **PowerShell**. 

Abrir PowerShell y ejecutar los siguientes comandos:

```powershell
# 1. Descargar e instalar Poetry
(Invoke-WebRequest -Uri https://install.python-poetry.org -UseBasicParsing).Content | python -

# 2. Agregar la ruta al PATH de forma permanente para tu usuario
[Environment]::SetEnvironmentVariable("Path", $env:Path + ";$env:APPDATA\Python\Scripts", "User")

# 3. Actualizar el PATH en la sesión actual de PowerShell (equivalente a 'source')
$env:Path += ";$env:APPDATA\Python\Scripts"

# 4. Verificar la instalación
poetry --version
```

**Nota:** Si el primer comando falla porque no reconoce `python`, cambiar por el lanzador nativo de Windows usando `py -` al final de la línea:

```powershell
(Invoke-WebRequest -Uri https://install.python-poetry.org -UseBasicParsing).Content | py -
```

## Descargar el proyecto y dependencias

Una vez con Poetry instalado, sincronizar los últimos cambios del repositorio e instalar las dependencias necesarias:

1. Posicionarse en la rama `development` y traer los últimos cambios del repositorio:
   ```bash
   git fetch
   git pull
   ```

2. Ingresar a la carpeta `admin`:
   ```bash
   cd admin
   ```

3. Instalar todas las dependencias del proyecto ejecutando:
   ```bash
   poetry install
   ```
   > **Aclaración:** Este comando instala de forma automática todas las dependencias y configuraciones requeridas por la cátedra. Al ejecutarlo, se saltean toda la configuración manual que hice la primera vez en el repositorio.
