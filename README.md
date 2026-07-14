# Atualização dos custos 

Para rodar o script é necessário instalar as dependencias listadas em requirements.txt

```bash
pip install -r requirements.txt
```

Após instalar as dependencias adicionar o arquivo **.env** na raiz do projeto e definir as seguintes variaveis:
- EMAIL
- PASSWORD
- HOST_DSI
- DSI_API_KEY
- PATH_SUPPLY_DRIVER
- PATH_DRIVER_SHEETS
- SHEET_ID
- RANGE

Com as variáveis de ambiente definidas basta executar o código

```bash
python3 main.py
```