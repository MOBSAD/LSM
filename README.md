# LSM — Linux Schedule Manager

> Seu tempo é finito. Seus impulsos não ajudam. O LSM coloca o dia em blocos e te faz pensar duas vezes antes de fugir deles.

O **LSM** é um gerenciador de tempo, trabalhos e tarefas para Linux, construído em torno de duas ideias:

- **Timeboxing:** cada tarefa ganha um bloco de horário definido. Sem bloco, sem "depois eu vejo".
- **Controle de impulsos:** encerrar um bloco cedo ou largar o contexto exige uma justificativa e passa por um cooldown. Não é proibição, é **fricção consciente**.

Feito para quem vive no terminal e no desktop Linux: leve, local, sem conta, sem nuvem.

## Princípios

- **Local primeiro:** seus dados ficam em `~/.local/share/lsm`, em SQLite.
- **Dependências mínimas:** PySide6 e a biblioteca padrão do Python.
- **Integrado ao sistema:** notificações via `notify-send` e estado do bloco ativo exposto para barras e scripts.
- **Reversível:** qualquer bloqueio é configurável e desfazível. Você manda, o LSM só cria atrito.

## Roadmap

| Módulo | Escopo                                                  | Status |
| ------ | ------------------------------------------------------- | ------ |
| 1      | Setup `uv`, estrutura base, README                      | ✅     |
| 2      | Modelo de dados: trabalhos, tarefas, blocos e conflitos | ⏳     |
| 3      | Controle de impulsos, monitor e notificações            | ⏳     |
| 4      | Interface gráfica em PySide6                            | ⏳     |
| 5      | Testes e integração (serviço de usuário)                | ⏳     |

## Requisitos

- Linux (testado em Arch + Hyprland/Wayland)
- Python 3.11+
- [`uv`](https://docs.astral.sh/uv/)
- `qt6-wayland` (Wayland) e `libnotify` (notificações, a partir do Módulo 3)

## Instalação e execução

```bash
git clone https://github.com/MOBSAD/LSM.git
cd LSM
uv sync
uv run lsm            # abre a janela
uv run lsm --paths    # mostra diretórios usados
uv run lsm --version
```

Se o Qt não achar o Wayland, force o XWayland: `QT_QPA_PLATFORM=xcb uv run lsm`.

## Controle de impulsos

- **Fricção:** encerrar um bloco antes do fim exige justificativa e um cooldown.
- **Monitor:** `uv run lsm monitor` envia notificações (`notify-send`) e atualiza `~/.local/state/lsm/estado.json`.
- **Status:** `uv run lsm status [--json]` mostra o bloco atual.
- **Config:** `uv run lsm config` cria `~/.config/lsm/config.json` (cooldown, avisos e bloqueios de apps).

## Estrutura

```
src/lsm/
├── core/      # regras de negócio (agenda, timeboxing, impulsos)
├── data/      # persistência (SQLite)
├── monitor/   # acompanhamento do bloco ativo e notificações
├── ui/        # interface PySide6
└── paths.py   # diretórios XDG
```

## Licença

A definir.
