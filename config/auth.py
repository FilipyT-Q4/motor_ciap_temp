# import subprocess

# serial = subprocess.check_output('wmic bios get serialnumber').decode("utf-8")
# serial: str = serial.split()[-1]
# pcs = {
#     "Fernando": "BRJ416GB3F",
#     "Danilo": "BRJ429JK2W",
#     "Leandro": "BRJ423HBST",
#     "Cristiane": "BRJ416GBRW",
#     "Lais": "BRJ416GBDQ",
#     "Emilena": "BRJ416GB6G",
#     "Caíque": "BRJ416GBCT",
#     "Gustavo": "BRJ416GBHX",
#     "Rodrigo": "BRJ416GBGD",
#     "Vinicius": "BRJ416GBGJ",
#     "Juliana": "BRJ416GB2J",
#     "Victor": "BRJ416G9ST",
#     "Gabriel": "BRJ416GBS8",
#     "Marcela": "BRJ416GBJS",
# }

# def get_active_user() -> str | None:
#     try:
#         for name, pc_serial in pcs.items():
#             if pc_serial == serial:
#                 return name

#         return None

#     except Exception as e:
#         return f"Erro ao validar usuário: {e}"