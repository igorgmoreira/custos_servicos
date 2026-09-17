import os, requests, json
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

sheets = {
    "2025": "1TzAnXw_d_xclPXF-g6lIVsvRst38yOGx4gkkAiNjK1o",
    "2026": "10DhY_ziA5u3sNA8smFc9PbhqtbydP85gOftncaHxljA",
}


class CustosServicos:
    """
    Classe para obter e atualizar custos de serviços.
    Compartilhar o sheets com o email: engenharia-ops@si-systems.iam.gserviceaccount.com
    adicionar ao .env a url da planilha
    """

    def __init__(self):
        self.token = self.get_token()
        resumo = {}
        for i in sheets:
            ano, id_sheets = i, sheets[i]
            custos = self.getCustosServicos(ano, id_sheets)
            if custos:
                resumo[ano] = self.update_database(custos, ano)

        self.print_resumo(resumo)

    def print_resumo(self, resumo):
        print("\n===== Resumo da execução =====")
        totais = {"validadas": 0, "enviadas": 0, "ignoradas": 0, "falhas": 0}
        for ano, r in resumo.items():
            print(
                f"Ano {ano}: validadas={r['validadas']} | enviadas={r['enviadas']} | "
                f"ignoradas={r['ignoradas']} | falhas_envio={r['falhas']}"
            )
            for chave in totais:
                totais[chave] += r[chave]
        print(
            f"Total: validadas={totais['validadas']} | enviadas={totais['enviadas']} | "
            f"ignoradas={totais['ignoradas']} | falhas_envio={totais['falhas']}"
        )

    def getCustosServicos(self, ano: str, id_sheets: str):
        """Obter custos de serviços da planilha."""

        base_url = (
            f"{os.getenv('HOST_DSI')}/{os.getenv('PATH_DRIVER_SHEETS')}/sheet/list"
        )

        range = os.getenv("RANGE")
        url = f"{base_url}?spreedSheetId={id_sheets}&range={range}"

        headers = {"X-API-KEY": os.getenv("DSI_API_KEY")}
        response = requests.get(url, headers=headers)

        try:
            return response.json()["data"][1:]
        except Exception as e:
            print("Erro ao obter custos de serviços:", e)
            return None

    def parse_date(self, value):
        try:
            return datetime.strptime(str(value).strip(), "%d/%m/%Y").strftime(
                "%Y-%m-%d"
            )
        except Exception:
            try:
                return (
                    datetime.strptime(str(value).strip(), "%Y-%m-%d %H:%M:%S")
                    .date()
                    .isoformat()
                )
            except Exception:
                return None

    def parse_float(self, value):
        try:
            if str(value).find(",") >= 0:
                value = str(value).replace(".", "").replace(",", ".")
            num = round(float(value), 2)
            return num if not (num != num) else 0
        except Exception:
            return 0

    def constroi_item(self, row, linha_atual, ano):
        dataServico = None
        dataInclusao = None
        valorTotal = 0
        custoAdicional = 0
        deslocamento = 0
        deslocamento_km = 0
        franquia = 0
        valorKm = 0
        pedagio = 0
        maoObra = 0

        dataServico = self.parse_date(row[3])
        if dataServico is None:
            print(
                f"[ATENÇÃO] Ano {ano}, linha {linha_atual}, OS {row[2]!r}: "
                f"DATA_SERVIÇO inválida ou vazia ({row[3]!r}). "
                f"Linha não enviada, corrigir na planilha."
            )
            return None

        dataInclusao = self.parse_date(row[4])
        valorTotal = self.parse_float(row[33])
        custoAdicional = self.parse_float(row[31])
        deslocamento = self.parse_float(row[30])
        deslocamento_km = self.parse_float(row[21])
        franquia = self.parse_float(row[26])
        valorKm = self.parse_float(row[28])
        pedagio = self.parse_float(row[27])
        maoObra = self.parse_float(row[32])

        return {
            "row_id": f"{ano}_{linha_atual}",
            "status": row[1],
            "ordem_de_servico": row[2],
            "data_servico": dataServico,
            "data_inclusao": dataInclusao,
            "classificacao": row[5],
            "cliente": row[7],
            "esn": row[8],
            "numero_cobli": row[9],
            "produto": row[11],
            "classificacao_produto": row[12],
            "status_ordem": row[13],
            "no_show": row[14],
            "observacao": row[15],
            "local_da_os": row[16],
            "prestador": row[17],
            "responsavel_finalizacao": row[18],
            "tabela_pagamento": row[19],
            "id_visita": row[20],
            "deslocamento_km": deslocamento_km,
            "franquia": franquia,
            "pedagio": pedagio,
            "valor_km": valorKm,
            "id_instalacao": row[29],
            "deslocamento": deslocamento,
            "custo_adicional": custoAdicional,
            "mao_de_obra": maoObra,
            "cobli_instalador": row[34],
            "fechamento": row[35],
            "consultor": row[36],
            "tpServico": row[6],
            "placa": row[10],
            "valorTotal": valorTotal,
        }

    def send_request(self, payload, page):
        url = "https://api.efop.cobli.co/v1/driver-installer/service-cost/save-items"
        headers = {"X-API-KEY": self.token, "Content-Type": "application/json"}
        try:
            response = requests.post(url, data=json.dumps(payload), headers=headers)
            print(
                f"Página {page} - Qtd items {len(payload)} - Status Code: {response.status_code}"
            )
            return response.status_code == 200
        except Exception as e:
            print(
                f"[ERRO] Página {page} - Qtd items {len(payload)} - Falha ao enviar: {e}"
            )
            return False

    def get_token(self):
        url = "https://api.efop.cobli.co/v1/driver-installer/authentication/finalizator"

        payload = json.dumps(
            {
                "email": os.getenv("EMAIL"),
                "password": os.getenv("PASSWORD"),
            }
        )
        headers = {"Content-Type": "application/json"}

        response = requests.request("POST", url, headers=headers, data=payload)

        return response.json()["token"]

    def update_database(self, custos, ano):
        payload = []
        page = 1
        ignoradas = 0
        enviadas = 0
        falhas = 0

        for index, row in enumerate(custos):
            item = self.constroi_item(row, index + 2, ano)
            if item is None:
                ignoradas += 1
                continue
            payload.append(item)
            if len(payload) == 1000:
                if self.send_request(payload, page):
                    enviadas += len(payload)
                else:
                    falhas += len(payload)
                payload = []
                page += 1

        if len(payload) > 0:
            if self.send_request(payload, page):
                enviadas += len(payload)
            else:
                falhas += len(payload)

        if ignoradas:
            print(f"Ano {ano}: {ignoradas} linha(s) ignorada(s) por DATA_SERVIÇO inválida.")

        return {
            "validadas": len(custos) - ignoradas,
            "enviadas": enviadas,
            "ignoradas": ignoradas,
            "falhas": falhas,
        }


if __name__ == "__main__":
    CustosServicos()
