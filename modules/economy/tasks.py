from discord.ext import commands, tasks
from datetime import time
from zoneinfo import ZoneInfo

from modules.economy import service as EconomyService
from modules.items import service as ItemsService

from core.user_data import db

from core import logging as logger

from config import BANCO_CENTRAL, MONEY_ICON

BRASILIA = ZoneInfo("America/Sao_Paulo")

def CalcInflation():
    data = db.get_all_data()
    data = [row for row in data if row[0] != BANCO_CENTRAL]
    data = sorted(data, key=lambda x: x[1] + x[2] + x[5], reverse=True)
    total = 0
    for pos, row in enumerate(data, start=1):
        t = row[1] + row[2] + row[5]
        total += t  # money + vault + bank

    average = round(total/pos)
    old_average = EconomyService.economy.get("total_money_per_capita")

    if old_average == 0: inflation = 1
    else: inflation = round(average/old_average, 4)
    EconomyService.economy["inflation"] = inflation
    EconomyService.economy["total_money_per_capita"] = average
    EconomyService.save_economy(EconomyService.economy)
    ItemsService.adjust_items_price(inflation)

    return inflation, average, old_average

# Imposto sobre saldo excedente
def ImpostoSobreSaldo():
    data = db.get_all_data()
    data = [row for row in data if row[0] != BANCO_CENTRAL]
    data = sorted(data, key=lambda x: x[1] + x[2] + x[5], reverse=True)
    i = 0
    total_collected = 0

    economy = EconomyService.economy

    tax_saldo = economy.get("tax_saldo")
    tax_minsaldo = economy.get("tax_minsaldo")
    tax_saldofactor = economy.get("tax_saldofactor")
    tax_saldomax = economy.get("tax_saldomax")

    if tax_saldo <= 0:
        return i, int(total_collected)

    for pos, row in enumerate(data[:10], start=1):
        user_id = row[0]
        saldo = row[5]

        if saldo <= tax_minsaldo:
            continue

        excedente = saldo - tax_minsaldo
        restante = excedente
        imposto = 0
        faixa = 0

        while restante > 0:
            valor = min(restante, tax_saldofactor)
            faixa += 1
            taxa = min(faixa * tax_saldo, tax_saldomax)

            imposto += valor * taxa
            restante -= valor

        total_collected+=imposto
        saldo = int(saldo - imposto)

        db.post_user_data("bank", user_id, saldo)
        i+=1

    EconomyService.add_user_bank(BANCO_CENTRAL, int(total_collected))
    logger.info(f"ImpostoSobreSaldo PSE: {i} {int(total_collected)}")
    return i, int(total_collected)

class Economy_tasks(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_ready(self):
        self.cycle.start()

    @tasks.loop(time=time(hour=0, minute=0, tzinfo=BRASILIA))
    async def cycle(self):
        try:
            i_PSE, total_collected = ImpostoSobreSaldo()
            inflation, average, old_average = CalcInflation()
            await logger.send_discord(self.bot, "Cycle concluido", f"Finalizado 24h\nPSE: `{i_PSE}` `{MONEY_ICON}{total_collected}`\nInflação: `{(inflation-1)*100}%` | per capita `{MONEY_ICON}{old_average}` -> `{MONEY_ICON}{average}`")

        except Exception as e:
                logger.error(f"Error cycle! {e}")

# ======================================================================
async def setup(bot: commands.Bot):
    print("[+] Tasks economy loaded")
    await bot.add_cog(Economy_tasks(bot))
