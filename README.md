# HideTBH

Mini aplicacao em Python para esconder e mostrar a janela do `TaskBarHero` usando atalho de teclado no Windows.

## O que isso faz

- monitora o atalho `Ctrl + Shift + H`
- esconde ou mostra a janela com titulo `TaskBarHero`
- encerra o script ao pressionar `Esc`
- mostra icone na bandeja com tooltip `HideTBH`
- menu de clique direito com opcoes `Abrir`, `Esconder` e `Fechar`
- grava eventos e erros em `logs/hide_tbh.log`
- limpa logs antigos e mantem somente os ultimos 7 dias
- limita o log aos ultimos 200 registros para nao acumular lixo

## Requisitos

- Windows
- Python 3 instalado e disponivel no PATH

## Como executar

```powershell
git clone <URL_DO_REPO>
cd hide-tbh
pip install -r requirements.txt
python hide-tbh.py
```

## Estrutura de pastas

```text
hide-tbh/
|- src/
|  |- hide_tbh/
|     |- app.py
|- hide-tbh.py
|- launch_hide_tbh.vbs
|- launch_hide_tbh.bat
|- build_exe.ps1
|- create_shortcut.ps1
|- EXECUTAVEL.md
|- logs/
```

## Download

Baixe a versao portatil mais recente:

- [Download do HideTBH-portable.zip](release/HideTBH-portable.zip)

## Log

O arquivo `logs/hide_tbh.log` e criado automaticamente e fica fora do versionamento pelo `.gitignore`.
