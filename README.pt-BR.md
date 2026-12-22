# GitMen

[![PyPI](https://img.shields.io/pypi/v/gitmen)](https://pypi.org/project/gitmen/)
[![Python](https://img.shields.io/pypi/pyversions/gitmen)](https://pypi.org/project/gitmen/)
[![Tests](https://github.com/lucasferreiralimax/gitmen/actions/workflows/tests.yml/badge.svg)](https://github.com/lucasferreiralimax/gitmen/actions/workflows/tests.yml)

**Gerencie vários projetos Git e Node.js de uma vez.** O GitMen olha todos os projetos de uma
pasta (`~/Documents` por padrão) e permite atualizar dependências, ver o status do Git, fazer
pull, auditoria e clone, tudo com um comando e uma tabela fácil de ler.

[English](README.md)

![gitmen status](https://raw.githubusercontent.com/lucasferreiralimax/gitmen/master/docs/images/status.pt.svg)

## Conteúdo

- [Instalação](#instalação)
- [Começo rápido](#começo-rápido)
- [Comandos](#comandos)
- [Atualizando dependências](#atualizando-dependências)
- [Configurações](#configurações)
- [Token do GitHub](#token-do-github)
- [Flags antigas](#flags-antigas)
- [Desenvolvimento](#desenvolvimento)

## Instalação

O GitMen precisa de Python 3.9+, Git e Node.js/npm. O [pipx](https://pipx.pypa.io) deixa ele isolado:

```bash
pipx install gitmen        # ou: pip install gitmen
gitmen doctor              # confere git, node, npm, gh, yarn, pnpm, bun
```

Autocompletar no terminal (bash, zsh, fish, PowerShell):

```bash
gitmen --install-completion
```

## Começo rápido

```bash
gitmen                     # menu interativo
gitmen install             # instala as dependências em todos os projetos
gitmen status              # branch, ↑↓ e alterações de todos os repositórios
gitmen outdated            # dependências desatualizadas de todos os projetos Node
gitmen update meu-app      # atualiza o meu-app para as versões mais recentes, commit e push
gitmen pull                # git pull --ff-only em tudo
```

Os projetos são nomes de pastas dentro da pasta base. Use `-b` para outra pasta, antes do comando:

```bash
gitmen -b ~/code status
```

## Comandos

| Comando | O que faz |
| --- | --- |
| `gitmen install [projetos]` | Instala as dependências em todos os projetos (npm, yarn, pnpm ou bun, por projeto), em paralelo. `--missing` só onde falta `node_modules`, `--frozen` instala exatamente o lockfile (`npm ci`). |
| `gitmen update <projetos>` | Atualiza as dependências para a versão mais recente, faz commit e push. |
| `gitmen outdated` | Tabela de pacotes desatualizados por projeto (`--details` mostra cada pacote) e oferece atualizar. |
| `gitmen audit` | Vulnerabilidades por severidade de cada projeto npm/pnpm. |
| `gitmen ncu <projetos>` | `npm-check-updates -u`, instala e faz commit. |
| `gitmen ng <projetos>` | `ng update` em projetos Angular e faz commit. |
| `gitmen expo <projetos>` | `expo install --fix` (sem commit, para você revisar). |
| `gitmen status` | Branch, sincronia (↑ à frente, ↓ atrás) e alterações. `--fetch` atualiza antes, `--dirty` esconde os repositórios limpos, `--files` lista os arquivos alterados. |
| `gitmen pull` | `git pull --ff-only` em todos os repositórios, em paralelo. |
| `gitmen run <comando>` | Roda um comando em todos os projetos com `package.json`, ex.: `gitmen run npm test`. |
| `gitmen clone <usuário> [repos]` | Clona os repositórios de um usuário. Pastas existentes são puladas. `--ssh`, `--no-forks`, `--no-archived`. |
| `gitmen github [usuário]` | Quem você segue e quem te segue de volta. |
| `gitmen doctor` | Confere ferramentas, identidade do Git, token do GitHub e pasta base. |
| `gitmen config` | Mostra ou altera as configurações. |
| `gitmen language [en\|pt]` | Idioma da interface. |

Cada comando tem a própria ajuda: `gitmen update --help`.

## Atualizando dependências

![gitmen update --dry-run](https://raw.githubusercontent.com/lucasferreiralimax/gitmen/master/docs/images/update.pt.svg)

```bash
gitmen update api,web                    # vários projetos, separados por vírgula
gitmen update api --dry-run              # só mostra o que mudaria
gitmen update api -i react,typescript    # pula alguns pacotes
gitmen update api -m "chore: deps"       # mensagem de commit própria
gitmen update api --test                 # roda o script de teste antes; desfaz se falhar
gitmen update api --pr                   # commit numa branch nova e abre um pull request (precisa do gh)
gitmen update api --no-push              # só o commit, sem push
```

Como funciona, em cada projeto:

1. Detecta o gerenciador de pacotes pelo campo `packageManager` do `package.json` ou pelo lockfile (npm, yarn, pnpm ou bun).
2. Lista as dependências diretas desatualizadas e instala a versão **mais recente**.
   Cada pacote continua na sua seção (`dependencies` ou `devDependencies`) e mantém o estilo
   de versão: `^1.0.0` vira `^2.0.0`, `~1.0.0` vira `~2.0.0` e uma versão exata `1.0.0` continua exata.
3. Faz commit só do `package.json` e do lockfile. Se esses arquivos já tinham alterações não
   commitadas, o projeto é pulado, para o seu trabalho nunca entrar no commit da atualização.
4. Faz push, ou abre um pull request com `--pr`.

Se a instalação ou os testes falharem, o `package.json` e o lockfile são restaurados.

A versão mais recente pode ser uma major, com mudanças incompatíveis. Use `--dry-run` ou
`gitmen outdated --details` antes, e `--test` quando o projeto tiver testes.

![gitmen outdated](https://raw.githubusercontent.com/lucasferreiralimax/gitmen/master/docs/images/outdated.pt.svg)

## Configurações

As configurações ficam em `~/.gitmen_config.json` (ou no arquivo da variável `GITMEN_CONFIG`):

```bash
gitmen config                                  # mostra tudo
gitmen config set base_dir ~/code              # pasta padrão de todos os comandos
gitmen config set ignore react,typescript      # sempre pula estes pacotes
gitmen config set commit_message "chore: deps" # mensagem de commit padrão
gitmen config set push false                   # commit sem push por padrão
gitmen config unset ignore                     # volta ao padrão
```

O `-b` e a variável `GITMEN_BASE` substituem o `base_dir` numa execução.

## Token do GitHub

O `gitmen clone` e o `gitmen github` funcionam sem token, mas aí o GitHub permite só 60
requisições por hora e lista só os repositórios públicos. O GitMen usa, nesta ordem:

1. `GITHUB_TOKEN` ou `GH_TOKEN`
2. o token salvo pelo `gitmen github --login` em `~/.gitmen_github.json` (legível só por você)

Com um token da sua própria conta, o `clone` também lista seus repositórios privados.

## Flags antigas

As flags do GitMen 0.4 e 0.5 continuam funcionando:

| Antiga | Nova |
| --- | --- |
| `gitmen -u app -i react -m "msg"` | `gitmen update app -i react -m "msg"` |
| `gitmen -n app` | `gitmen ncu app` |
| `gitmen -a` | `gitmen outdated` |
| `gitmen -g` | `gitmen status` |
| `gitmen -s npm test` | `gitmen run npm test` |
| `gitmen -v` | `gitmen --version` |

## Desenvolvimento

```bash
git clone https://github.com/lucasferreiralimax/gitmen.git
cd gitmen
pipx install -e . --force   # ou: pip install -e ".[dev]"
pytest
```

Veja o [CONTRIBUTING.md](CONTRIBUTING.md) e o [changelog](CHANGELOG.md).

## Contato

### :performing_arts: Com quem você pode conversar sobre o projeto?

#### Who can you talk to about the project?

#### ¿Con quién puedes hablar sobre el proyecto?

#### С кем вы можете поговорить о проекте?

#### 誰がプロジェクトについて話すことができますか？

#### À qui pouvez-vous parler du projet?

#### Proje ile ilgili kiminle konuşabilirsin ?

#### 你能谈谈这个项目吗？

- :ghost: [@lucasferreiralimax](https://github.com/lucasferreiralimax)
- :email: [lucasferreiralimax@gmail.com](mailto:lucasferreiralimax@gmail.com)
