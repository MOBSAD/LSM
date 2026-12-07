# LSM — Linux Schedule Manager

[🇧🇷 Português](#português) | [🇺🇸 English](#english)

---

<a id="português"></a>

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
| 2      | Modelo de dados: trabalhos, tarefas, blocos e conflitos | ✅     |
| 3      | Controle de impulsos, monitor e notificações            | ✅     |
| 4      | Interface gráfica em PySide6                            | ✅     |
| 5      | Testes e integração (serviço de usuário)                | ✅     |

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

## Integração com o sistema

```bash
uv tool install --editable .      # comando `lsm` no PATH
mkdir -p ~/.config/systemd/user ~/.local/share/applications
cp contrib/systemd/lsm-monitor.service ~/.config/systemd/user/
cp contrib/lsm.desktop ~/.local/share/applications/
systemctl --user daemon-reload
systemctl --user enable --now lsm-monitor.service
```

- **Waybar:** módulo pronto em `contrib/waybar/` (lê `~/.local/state/lsm/estado.json`).
- **Hyprland:** o `app_id` da janela é `lsm`.

## Testes

```bash
uv run pytest -q
```

## Estrutura

```text
src/lsm/
├── core/      # regras de negócio (agenda, timeboxing, impulsos)
├── data/      # persistência (SQLite)
├── monitor/   # acompanhamento do bloco ativo e notificações
├── ui/        # interface PySide6
└── paths.py   # diretórios XDG
```

## Licença

A definir.

---

<a id="english"></a>

# LSM — Linux Schedule Manager (English)

> Your time is finite. Your impulses don't help. LSM splits your day into blocks and makes you think twice before bailing on them.

**LSM** is a time, project, and task manager for Linux built around two core ideas:

- **Timeboxing:** every task gets a fixed time block. No block, no "I'll do it later."
- **Impulse control:** ending a block early or breaking context requires a justification and goes through a cooldown. It's not a hard ban—it's **conscious friction**.

Built for people who live in the Linux terminal and desktop: lightweight, local, no accounts, no cloud.

## Principles

- **Local-first:** your data lives in `~/.local/share/lsm` using SQLite.
- **Minimal dependencies:** PySide6 and the Python standard library.
- **System-integrated:** desktop notifications via `notify-send` and active block state exposed for status bars and scripts.
- **Reversible:** every block rule is configurable and undoable. You stay in control; LSM just adds friction.

## Roadmap

| Module | Scope                                                   | Status |
| ------ | ------------------------------------------------------- | ------ |
| 1      | `uv` setup, base structure, README                      | ✅     |
| 2      | Data model: projects, tasks, blocks, and conflict checks | ✅     |
| 3      | Impulse control, monitor daemon, and notifications      | ✅     |
| 4      | PySide6 graphical interface                             | ✅     |
| 5      | Tests and system integration (user service)             | ✅     |

## Requirements

- Linux (tested on Arch + Hyprland/Wayland)
- Python 3.11+
- [`uv`](https://docs.astral.sh/uv/)
- `qt6-wayland` (Wayland) and `libnotify` (notifications, starting in Module 3)

## Installation and Usage

```bash
git clone https://github.com/MOBSAD/LSM.git
cd LSM
uv sync
uv run lsm            # opens the window
uv run lsm --paths    # prints XDG paths used
uv run lsm --version
```

If Qt fails to detect Wayland, force XWayland: `QT_QPA_PLATFORM=xcb uv run lsm`.

## Impulse Control

- **Friction:** ending a block before it finishes requires a written justification and a cooldown timer.
- **Monitor:** `uv run lsm monitor` sends notifications (`notify-send`) and updates `~/.local/state/lsm/estado.json`.
- **Status:** `uv run lsm status [--json]` outputs the current active block.
- **Config:** `uv run lsm config` generates `~/.config/lsm/config.json` (cooldowns, alerts, and app blockers).

## Project Structure

```text
src/lsm/
├── core/      # business logic (schedule, timeboxing, impulses)
├── data/      # persistence layer (SQLite)
├── monitor/   # active block tracking and notifications
├── ui/        # PySide6 interface
└── paths.py   # XDG base directories
```

## License

TBD.