# Pesquisa: concorrentes e tecnologia para o app nativo — Varedura

Pesquisa feita em 28/11/2026. Serve de base para decidir com o que trocar a TUI Textual e onde o Varedura se posiciona.

**Como ler a verificação.** Cada afirmação veio de uma página consultada nesta data. O que só apareceu em trecho de resultado de busca, sem a página ter sido aberta, está marcado com **(B)**. O que não foi achado em fonte está escrito **não confirmado**. Vários sites oficiais bloquearam a leitura automática (fcc.gov, ofcom.org.uk, eur-lex, speedtest.net, vmgchile.cl), então essas linhas dependem mais de (B).

## 1. Resumo

- **Nenhum concorrente junta as cinco coisas que o Varedura faz**: medição contínua, vários provedores de teste, registro de quedas com hora e duração, comparação com o contrato além da velocidade (latência, disponibilidade, franquia, fidelidade, chamados) e laudo gerado localmente.
- O mercado se divide em dois grupos que não se encontram. **Medidores oficiais** (Alemanha, Áustria, Itália, Tchéquia, Chile) comparam com o contrato e valem como prova, mas só no próprio país, só para velocidade e em campanhas curtas e manuais. **Monitores contínuos** (Orb, Fing, PingPlotter, Speedtest Tracker, SIMET Box) medem 24 h, mas não conhecem o contrato nem geram laudo.
- **Tecnologia recomendada**: primeiro extrair um motor sem interface sobre `monitor/`; depois **Flet** como interface única (Windows, Linux, Android), **condicionado a um teste de 1–2 dias** de medição em segundo plano no Android. Se o teste falhar, **casca Android em Kotlin com Chaquopy** consumindo o mesmo motor, e Flet só no desktop.
- O risco do projeto não é a interface: é a **medição 24 h no Android** (tipos de foreground service, Doze, política do Google Play).
- **Achado que afeta o laudo atual**: a régua vigente da Anatel (RQUAL) é coletiva, por município. O preset `br_anatel` usa jitter de 50 ms e disponibilidade de 99 %, enquanto o documento de valores de referência atual traz 40 ms e 98 %/99,99 %. Detalhes em §4.

## 2. Concorrentes

A última coluna diz o que falta em cada um em relação ao Varedura.

### 2.1 Brasil

| Ferramenta | Plataformas | O que mede | Compara com o plano? | Prova / laudo | 24 h? | Preço | O que falta |
|---|---|---|---|---|---|---|---|
| **Brasil Banda Larga** (ESAQ / ABR Telecom) | Web, iOS, Android (B) | Down, up, latência, jitter, perda | Não; manda consultar o contrato | Histórico, média e CSV. É o medidor indicado pela Anatel; só os testes em Android entram nos indicadores do RQUAL. Valor de prova individual: não confirmado | Não, manual | Grátis | Contínuo, quedas, contrato, laudo |
| **Anatel Qualidade** (app, dez/2025) | Android, iOS | Velocímetro fixo e móvel; selos e indicadores por município | Não confirmado | Histórico; exportação não confirmada | Não confirmado | Grátis | Contínuo, quedas, contrato, laudo |
| **SIMET** (NIC.br), web e apps | Web, Android, iOS, Windows, macOS, Linux | Down, up, latência, perda; jitter (B) | Não mencionado | Gráficos e "relatório detalhado" exportável para o provedor. Base do futuro canal oficial (acordo Anatel–NIC.br de 21/08/2024); sem status oficial hoje | Automático não descrito | Grátis não confirmado | Contínuo, quedas, contrato |
| **SIMET Box** (NIC.br) | Firmware OpenWrt para roteador; Debian | Velocidade, latência, jitter, perda, IPv4/IPv6 | Relatório "ajuda a ver se a operadora entrega"; comparação automática não confirmada | Relatórios; valor oficial não confirmado | **Sim, 24/7** | Código livre; preço de unidades não informado | Exige roteador compatível; sem contrato, quedas individuais, chamados ou laudo |
| **Minha Conexão** (grupo MelhorPlano) | Web, Android, iOS | Ping, down, up; notas para jogos e streaming | **Sim**, só velocidade; método não detalhado | Histórico com conta; sem exportação mencionada | Não mencionado | Grátis (aparente) | Contínuo, quedas, laudo; pertence a um comparador com planos patrocinados |
| **nPerf** | Web, Android, iOS, PC/Mac | Down, up, latência; navegação e streaming | Não mencionado | Histórico limitado; CSV parcial no premium (B) | Não encontrado | Grátis; premium ~€2/ano (B) | Tudo além do teste pontual |
| **Speedtest (Ookla)** | iOS, Android (B); demais não confirmados | Down, up, ping; teste de vídeo (B) | Não | Histórico no app | Não confirmado | Grátis com anúncios (B) | Tudo além do teste pontual |
| **Testar Minha Internet** | Web | Down, up, ping, jitter | Não | Sem PDF nem histórico; ainda ensina 40/80 como vigente | Não | Grátis | Tudo |
| **Anatel Consumidor**, **consumidor.gov.br**, **Reclame Aqui** | Web, apps, telefone 1331 | Não medem; são canais de reclamação | — | Anatel exige protocolo prévio na operadora e dispensa prova no registro; operadora responde em 10 dias | — | Grátis | São o destino do laudo, não concorrentes |

**Não foi encontrado nenhum app ou serviço brasileiro que gere um laudo pronto para Procon, Anatel ou juizado.** Os guias mandam juntar capturas de tela com data e hora.

### 2.2 América Latina

| País / ferramenta | Plataformas | Compara com o plano? | Valor de prova | 24 h? | O que falta |
|---|---|---|---|---|---|
| **Chile** — app do Organismo Técnico Independente (Lei 21.046) | Computador ligado por cabo; sistemas não confirmados | **Sim**, contra a velocidade média garantida | **Sim**: o relatório é anexado à reclamação na operadora ou na Subtel e dá direito a desconto ou adequação do plano | Não; teste manual sob condições rígidas | Contínuo, quedas, cláusulas além da velocidade |
| **México** — "Conoce tu Velocidad" (IFT, 2021) | Web | Não indicado | Não indicado; se segue ativa: não confirmado | Não | Tudo além do teste |
| **Peru** — OSIPTEL | Sistema do regulador, não do usuário | Sim, 70 % da contratada (desde 03/12/2022) | Supervisão trimestral; uso pelo consumidor não indicado | — | Ferramenta para o consumidor |
| **Argentina** (ENACOM), **Colômbia** (CRC) | Sem medidor oficial encontrado (B) | — | Argentina: piso de 50 % por cabo segundo fonte secundária; exige protocolo prévio | — | Ferramenta para o consumidor |

### 2.3 Medidores oficiais no exterior

| Ferramenta (país) | Plataformas | O que mede | Compara com o contrato? | Valor legal | 24 h? | Preço | O que falta |
|---|---|---|---|---|---|---|---|
| **Breitbandmessung** (Alemanha, BNetzA) | Desktop Windows, macOS, Linux; navegador; apps iOS/Android | Down, up | Sim: mínima, normalmente disponível e máxima | **Sim**: o protocolo de medição dá redução de preço ou rescisão | Não; campanha de 30 medições em 3 dias | Grátis | Só velocidade, só Alemanha, sem quedas nem contínuo |
| **RTR-Netztest certificado** (Áustria) | Navegador em PC; apps comuns iOS/Android (B) | Down, up, ping | Não avalia; só documenta | **Sim**: prova prima facie em acesso fixo (PDF assinado) | Ciclos de 2 h; **não detecta queda total** | Grátis | Quedas, veredito, contínuo |
| **MisuraInternet / Ne.Me.Sys** (Itália, AGCOM) | Software para PC | Down, up, RTT | Sim, contra os valores garantidos | **Sim**: certificado prova o descumprimento e permite rescisão sem multa | Sessão automática de até 3 dias por cabo | Grátis | Contínuo permanente, quedas, outras cláusulas |
| **ČTÚ NetTest certificado** (Tchéquia) | Navegador em PC por cabo | Down, up | Sim; o usuário informa o contrato | **Sim**: resultado conclusivo, com foto da ligação | 6 testes em 1h30 | Não mencionado | Contínuo, quedas |
| **NET.mede** (Portugal, ANACOM) | Web, apps (B) | 6 parâmetros (B) | Sim; usuário informa a velocidade (B) | PDF/JPEG; peso de prova só segundo a imprensa | Não confirmado | Grátis (B) | Contínuo, quedas |
| **AKOS Test Net** (Eslovênia) | Navegador, iOS, Android, desktop | Down, up, ping, sinal | Não confirmado | A norma define a "velocidade real" como a medida por ele (B) | Modo loop | Não informado | Contrato, laudo |
| **ARCEP** (França) | Mapas; API nas boxes; Wehe | Cobertura; throttling | A API informa a velocidade contratada ao medidor de terceiros | Sem medidor oficial probatório | Não | Grátis | Não é ferramenta de prova |
| **Ofcom** (Reino Unido) | Código voluntário, não ferramenta (B) | — | Velocidade mínima garantida na venda | Saída sem multa após 30 dias sem correção; sem medidor formal | — | — | Ferramenta para o consumidor |
| **FCC Speed Test** e rótulos de banda larga (EUA) (B) | iOS, Android | Não confirmado | Não; o rótulo declara velocidade e latência "típicas", franquia, prazo e multa | Sem prova individual | Testes periódicos só no Android | Grátis | Contrato, laudo |
| **SamKnows Whitebox** (Ofcom, FCC, ACCC) (B) | Hardware em voluntários | Velocidade, latência, quedas | Só em relatórios agregados | Sem prova individual | Sim, só para painelistas | Grátis para voluntários | Não é para o consumidor comum |
| **TRAI MySpeed** (Índia) (B) | Android, iOS, web | Down, up, latência, perda, jitter | Não confirmado | Sem prova individual confirmada | Não confirmado | Grátis | Contrato, laudo |

Espanha (CNMC) e Países Baixos (ACM) exigem mínima, normalmente disponível e máxima no contrato, mas não têm medidor com valor de prova. A Eslováquia lançou um medidor certificado (B).

### 2.4 Apps comerciais e independentes

| Ferramenta | Plataformas | O que mede | Compara com plano? | Laudo / exportação | 24 h? | Preço | O que falta |
|---|---|---|---|---|---|---|---|
| **Orb** (ex-equipe do Speedtest) | Windows, macOS, Linux, iOS, Android, Raspberry Pi, Docker, roteadores, NAS | Nota 1–100 de responsividade, confiabilidade e velocidade | Não | Sem laudo; nuvem, API | **Sim**, contínuo; alerta de queda no grátis | Grátis; Pro US$ 20/mês ou US$ 200/ano | Contrato, laudo; histórico longo é pago |
| **Fing** (Desktop, Agent, Fingbox) | Windows, macOS; Agent em Linux/Docker; móvel | Speedtest, dispositivos, ping, traceroute | Não confirmado | Relatório de rede e de ISP | Speedtest agendado e detecção de queda nos planos pagos | Grátis; Premium US$ 8,99/mês; Professional US$ 19,99/mês | Contrato, régua, laudo de reclamação |
| **PingPlotter** | Windows, macOS; Linux só na nuvem | Latência, perda, jitter, MOS, traceroute | Não | Relatório compartilhável; sem laudo formal | Contínuo; grátis guarda 10 min | Grátis; a partir de US$ 6,99/mês | Velocidade, contrato, laudo |
| **Net Uptime Monitor** | Windows | Quedas (hora, duração, contagem) com 3 alvos | Não | Log em texto para o ISP | **Sim** | US$ 9,95 vitalício | Velocidade, contrato, laudo; só Windows |
| **GlassWire** | Windows, Android | Uso de dados por app, alerta de franquia | Franquia sim (B) | Exportação só no Premium | Contínuo, mas monitora tráfego, não qualidade | Grátis; Premium desde US$ 2,99/mês | Qualidade, quedas, contrato |
| **TestMy.net** | Web | Down, up | Não | Resultados com conta | Automático, no máximo 2 h por execução (fonte secundária) | Não confirmado | Contínuo real, contrato |
| **Fast.com**, **Cloudflare Speed Test**, **M-Lab**, **SpeedOf.Me**, **Opensignal/Meteor** | Web e apps | Down, up, latência (Cloudflare também jitter) | Não | Cloudflare baixa as medições; M-Lab publica dados abertos, IP incluído | Não | Grátis | Tudo além do teste pontual |
| **Downdetector** (B) | Web, apps | Relatos de usuários; não mede a sua linha | Não | Não | — | Grátis | Complementar: confirma se a queda é geral |

### 2.5 Código aberto auto-hospedado

| Projeto | Plataformas | O que mede | Compara com plano? | Laudo | Agendado? | O que falta |
|---|---|---|---|---|---|---|
| **Speedtest Tracker** | Docker | Down, up, ping, perda (Ookla) | Só limiar absoluto para alerta | Não | Cron | Quedas, contrato, laudo; exige Docker |
| **MySpeed** | Linux, Windows, Docker | Down, up, ping; Ookla, LibreSpeed, Cloudflare | Não | Não | Cron | Quedas, contrato, laudo |
| **SmokePing** | Linux | Latência e perda | Não | Só gráficos | Contínuo | Velocidade, contrato, laudo |
| **Uptime Kuma** | Docker, Node.js | Ping, HTTP, TCP, DNS | Não | Não | Contínuo | Velocidade, contrato, laudo |
| **internet-pi** | Raspberry Pi/Debian | Speedtest, uptime e ping em Grafana | Não | Não | Sim | Contrato, laudo; exige montar infraestrutura |
| **LibreSpeed**, **OpenSpeedTest** | Servidor próprio | Down, up, ping, jitter | Não | Não | Não | Medem até o seu servidor, não o contrato |
| **Bots que tuítam para o ISP** (B) | Scripts | Speedtest periódico | Um limiar fixo no código | Só o tuíte | Sim | Tudo, mas provam que a demanda existe |

## 3. Lacunas do mercado que o Varedura pode ocupar

1. **Contínuo com contrato.** Quem mede 24 h não conhece o plano; quem conhece o plano mede por três dias. O Varedura já faz os dois.
2. **Contrato inteiro, não só velocidade.** Nenhum medidor cobre disponibilidade, latência como cláusula, franquia, fidelidade e chamados. A RTR austríaca declara que não detecta queda total.
3. **Quedas com hora e duração, no mesmo documento da velocidade.** Hoje isso exige duas ferramentas (por exemplo Net Uptime Monitor e Speedtest Tracker). No Brasil é a base do ressarcimento por interrupção.
4. **Régua de vários países.** A prova oficial é sempre nacional. Um conjunto de presets (`PRESETS` já existe) com as regras alemã, austríaca, italiana, tcheca, chilena e peruana não tem equivalente.
5. **Modo "campanha oficial".** Imitar o protocolo do regulador local (ex.: 30 medições em 3 dias por cabo na Alemanha; 10 testes em dias e horários diferentes no Brasil) e, onde houver medidor oficial, orientar o usuário a rodá-lo também. A regra de cabo (`wired_only`) já segue o que todos os oficiais exigem.
6. **Laudo local e privado.** Os oficiais pedem cadastro e envio ao regulador; o M-Lab publica o IP; Orb e Fing cobram pelo histórico.
7. **Medição ligada ao protocolo de atendimento.** Anatel e ENACOM exigem protocolo prévio na operadora; nenhuma ferramenta junta medição e chamados.
8. **Vários provedores de teste na mesma sessão.** Só o MySpeed alterna três; os oficiais usam um servidor próprio.
9. **No Brasil, laudo com a régua certa.** Não existe gerador de laudo, e muitos sites ainda ensinam 40/80 como norma vigente.

**Limite a declarar com honestidade:** o laudo do Varedura não tem o valor legal automático dos certificados oficiais. Ele é evidência contínua do consumidor, complementar à medição oficial.

## 4. Régua brasileira hoje (afeta o laudo)

- **Metas 40 %/80 % (Res. 574/2011)**: revogadas. A revogação integral ficou condicionada ao primeiro documento de valores de referência do RQUAL, vigente desde 02/03/2022. Não há uma frase oficial única dizendo a data; é a leitura conjunta de três páginas da Anatel.
- **RQUAL (Res. 717/2019)**: vigente, mas mede **o município**, não o assinante. Valores atuais (Resolução Interna 444/2025): latência 80 ms, **jitter 40 ms**, perda 2 %, **disponibilidade 98 % / 99,99 %**, velocidade por faixas de corte (5 e 25 Mbit/s). A Anatel diz que os testes do consumidor têm caráter informativo.
- **Prova individual**: o RGC novo (Res. 765/2023, vigência plena desde 01/09/2025), art. 37, §6º, remete ao Manual Operacional do RQUAL. Se os "10 testes em dias e horários diferentes no canal oficial" continuam no manual v3.1: não confirmado. O canal oficial baseado no SIMET: lançamento não confirmado.
- **O que o laudo pode alegar com segurança**: descumprimento do contrato ou da oferta; ressarcimento automático por interrupção (art. 32 do RQUAL); multa de fidelidade vedada quando a prestadora descumpre obrigação, com ônus da prova dela (RGC art. 37, §2º, II); fidelização máxima de 12 meses (art. 36); reclamação resolvida em 7 dias (art. 10).

**Divergência com o código atual**: `docs/rede.md` §4.1 registra o preset `br_anatel` com jitter de 50 ms e disponibilidade de 99 %. O laudo já os trata como referência e não como norma, mas vale revisar os números e citar o RGC 765 em vez de só as metas antigas. Fica como pendência; nada foi alterado.

## 5. Tecnologias para o app nativo

### 5.1 Fronteira atual

O núcleo em `monitor/` (`plan_profiles.py`, `contract_compliance.py`, `contract_view.py`, `outage_log.py`, `tickets.py`, `data_usage.py`) não importa `textual`, `rich` nem `cli`, e `tests/test_core_boundaries.py` garante isso. `build_contract_panel()` devolve `ContractPanelState`, só texto e situação lógica; `cli/textual_contract.py` apenas desenha. Ainda estão presos à TUI ou ao sistema: o laço de medição (pings repassados por `ContractMixin._contract_observe_ping`), o agendamento em segundo plano (`schtasks` no Windows, `cron` no Termux) e as demais abas (diagnóstico, reparos, portas, câmeras, Docker).

### 5.2 O que vale para qualquer escolha

- **Python 3.14 no Android deixou de ser bloqueio.** O CPython publica binários Android oficiais (3.14.10 e 3.15.2, de 25/10/2026); Android e iOS seguem como plataformas de nível 3.
- **Pacotes com extensão C dependem de índices paralelos.** O Pillow 13.0.0 no PyPI não tem wheel Android, e tanto `reportlab` 5.1.2 quanto `fpdf2` 2.9.0 dependem de Pillow. O laudo PDF no Android depende de o Pillow vir do índice do Flet (tem a 13.0.0), do repositório do Chaquopy (não confirmado) ou de receita do python-for-android.
- **Regras do Android para medir continuamente:**
  - *Tipo de foreground service*: `dataSync` tem teto de 6 h a cada 24 h (alvo Android 15+) e não inicia no boot; `connectedDevice` é para dispositivos externos. O candidato é **`specialUse`**, com justificativa revisada pelo Google Play.
  - *Google Play*: declaração obrigatória por tipo, com descrição e vídeo. Aprovação de um monitor 24 h é possível, não garantida.
  - *Doze*: com tela apagada, parado e fora da tomada, o sistema suspende a rede. Medição 24 h de verdade exige isenção de otimização de bateria ou aparelho na tomada. O Play restringe o pedido direto da isenção; abrir a tela de configurações é permitido.
  - *WorkManager*: mínimo de 15 min, horário inexato, não roda em Doze. Serve para speedtest agendado, não para ping contínuo.
  - *Ping sem root*: o Android permite socket ICMP de datagrama sem privilégio. Executar `/system/bin/ping` de dentro de um app não está confirmado em documentação, embora funcione no Termux. Ordem sugerida: socket ICMP, depois `ping`, depois tempo de conexão TCP.

### 5.3 Comparação

Esforço estimado para um desenvolvedor sozinho com o núcleo pronto.

| Opção | Windows / Linux / Android | Versão vista | Python no Android | Segundo plano no Android | Esforço | Riscos |
|---|---|---|---|---|---|---|
| **Flet** (interface em Python) | Sim / Sim / Sim (+ iOS, macOS, web) | 1.1.4, 26/11/2026 | CPython 3.14.10 embarcado; wheels de pypi.org e pypi.flet.dev | **Não confirmado.** Desde a 1.1.0 dá para declarar serviços no `pyproject.toml`, mas a classe do serviço é nativa; nada documenta Python rodando nele | Baixo a médio | 1.0 recente, com quebras entre versões; poucos mantenedores; dependência do índice próprio; APK grande (tamanho não confirmado) |
| **Toga + Briefcase** (BeeWare) | Sim / Sim / Sim (+ iOS, macOS) | Toga 0.5.7; Briefcase 0.4.7 | Via Chaquopy, 3.14 | Sem API; serviço em Kotlin/Java por conta própria | Médio a alto | Ainda 0.x; poucos widgets no Android |
| **Kivy + Buildozer / python-for-android** | Sim / Sim / Sim (+ iOS) | Kivy 2.3.2; p4a 2026.5.9 | 3.14.2 no ramo de desenvolvimento; versão do release não confirmada | **Viável e documentado**: serviço Python em processo separado, com tipo de foreground service | Médio | p4a ficou de 01/2024 a 05/2026 sem release; interface não nativa; compila só em Linux/macOS (WSL2 serve) |
| **PySide6 / Qt** | Sim / Sim / parcial | 6.12.0 | Via p4a, 3.14 | Não coberto na documentação | Baixo no desktop, alto no Android | Compila só em Linux/macOS; LGPL; iOS não |
| **NiceGUI / pywebview** | Sim / Sim / não oficial | NiceGUI 4.1.0 | Só via p4a | Só se empacotado com p4a | Baixo no desktop, incerto no Android | Android não suportado |
| **textual-serve** | Navegador; não é app | 1.1.3 (11/2025) | Continua exigindo Termux | Não resolve | Muito baixo | Não atende; serve de ponte |
| **Flutter + Python local** | Sim / Sim / Sim | serious_python 6.1.3 | serious_python (3.14) | Os plugins rodam Dart; Python dentro do serviço não confirmado | Alto | É o Flet sem a camada Python, com duas linguagens |
| **Tauri 2** | Sim / Sim / só a interface | 2.13.0 | **Sidecar não existe em mobile** (confirmado por mantenedor) | Exigiria plugin Kotlin próprio | Médio no desktop, alto no Android | Três linguagens |
| **Kotlin + Compose Multiplatform** | Sim / Sim / Sim | 1.12.2 | Chaquopy no Android; no desktop, processo Python separado | **Viável e robusto** | Alto | Curva de Kotlin; dois modos de hospedar Python |
| **App Android com Chaquopy** | Só Android | 17.2.0, 26/10/2026, licença MIT | 3.10 a 3.15 | **Viável e documentado**: Python inicia a partir de um `Service` | Médio | Segundo front-end; 3.14 com poucos wheels; `multiprocessing` quase indisponível; `subprocess` não mencionado |
| **React Native / Expo**, **.NET MAUI / Avalonia** | Não cobrem o desktop ou são stack estranha | — | Sem via oficial | Módulo nativo próprio | Alto | Descartar |

## 6. Recomendação

**Decisão: motor sem interface primeiro, Flet como interface, com um teste de segundo plano no Android antes de se comprometer.**

Por quê:

- É o único caminho com interface em Python e um só código para Windows, Linux e Android, e `ContractPanelState` se mapeia direto em telas.
- Embarca Python 3.14 e tem Pillow 13 no próprio índice, o que destrava o laudo PDF.
- O ponto fraco (segundo plano no Android) é barato de testar antes de investir na interface.

**Plano B, se o teste falhar:** casca Android pequena em Kotlin com Chaquopy 17.2 e foreground service `specialUse`, lendo o mesmo motor; Flet (ou a TUI) fica no desktop. É a rota com segundo plano documentado de ponta a ponta. A alternativa 100 % Python é Kivy + python-for-android, ao custo de uma interface menos nativa.

**Fica de fora:** Tauri (sem sidecar em mobile), PySide6 no Android, NiceGUI, React Native, MAUI, Avalonia e Compose Multiplatform.

O serviço local com API HTTP, deixado como evolução futura, **só é necessário se a interface ficar em outro processo** (plano B com outra linguagem). Com Flet, o motor é chamado no mesmo processo.

### Próximos passos

1. **Motor sem interface** sobre `monitor/`: iniciar e parar a medição, entregar `ContractPanelState` em JSON, persistir como hoje. A TUI vira o primeiro cliente, então nada quebra. Estender `tests/test_core_boundaries.py` ao motor.
2. **Teste no Android (1–2 dias)**: APK Flet mínimo com foreground service `specialUse` e notificação, ping em thread Python, tela apagada por algumas horas, com e sem isenção de bateria, e com o app removido dos recentes. No mesmo APK, testar socket ICMP e `ping`. Critério: o Python continua medindo.
3. **Decidir** entre Flet em tudo ou plano B no Android.
4. **Painel Contrato em Flet no desktop**, depois as demais telas de rede. Câmeras, Docker e reparos podem ficar na TUI por mais tempo.
5. **APK por distribuição direta** primeiro; Google Play só com o serviço estável e o vídeo de demonstração pronto.
6. **Laudo PDF no Android por último**, depois de confirmar o wheel do Pillow no índice escolhido.
7. **Em paralelo, no núcleo**: revisar o preset `br_anatel` (§4) e acrescentar presets de outros países, começando pelo modelo europeu de mínima / normalmente disponível / máxima.

### O que esta pesquisa não cobriu

- Tamanho real de APK em qualquer opção.
- Requisitos de inclusão do F-Droid.
- Presença de Pillow 13 para Python 3.14 no repositório do Chaquopy.
- Texto do Manual Operacional do RQUAL v3.1.
- Speedtest.net, Ofcom, FCC e o medidor chileno não puderam ser abertos; as linhas correspondentes dependem de trechos de busca.

## 7. Fontes

### Régua e canais no Brasil

- Anatel, dúvidas frequentes de qualidade: https://www.gov.br/anatel/pt-br/dados/qualidade/qualidade-dos-servicos/duvidas-frequentes/
- Anatel, regras de qualidade: https://www.gov.br/anatel/pt-br/dados/qualidade/qualidade-dos-servicos/regras
- Anatel, regulamento (RQUAL, valores de referência, manual): https://www.gov.br/anatel/pt-br/dados/qualidade/qualidade-dos-servicos/regulamento
- Anatel, indicadores SCM antigos: https://www.gov.br/anatel/pt-br/dados/qualidade/qualidade-dos-servicos/indicadores-de-qualidade-do-servico-de-banda-larga-fixa-scm
- Anatel, velocidade de conexão: https://www.gov.br/anatel/pt-br/consumidor/conheca-seus-direitos-2/banda-larga/velocidade-de-conexao
- Anatel, Procon ou Juizados: https://www.gov.br/anatel/pt-br/consumidor/quer-reclamar/anatel-procon-ou-juizados-especiais
- Res. 574/2011: https://informacoes.anatel.gov.br/legislacao/resolucoes/2011/57-resolucao-574
- Res. 717/2019 (cópia): https://www.normasbrasil.com.br/norma/resolucao-717-2019_451786.html
- Res. 765/2023: https://informacoes.anatel.gov.br/legislacao/resolucoes/2023/1900-resolucao-765
- Resolução Interna 444/2025: https://informacoes.anatel.gov.br/legislacao/resolucoes-internas/2032-resolucao-interna-444
- Acordo Anatel–NIC.br: https://teletime.com.br/21/08/2024/anatel-e-nic-br-fecham-acordo-para-medicao-de-qualidade-na-banda-larga/

### Concorrentes no Brasil e América Latina

- Brasil Banda Larga: https://www.brasilbandalarga.com.br/ · https://apps.apple.com/br/app/brasil-banda-larga/id689960289
- Anatel Qualidade: https://apps.apple.com/br/app/anatel-qualidade/id6740404842
- SIMET: https://simet.nic.br/ · https://medicoes.nic.br/ · https://medicoes.nic.br/consumidor/ · https://medicoes.nic.br/simetbox/
- Minha Conexão: https://www.minhaconexao.com.br/
- MelhorPlano: https://melhorplano.net/tecnologia/procon-reclamacao
- nPerf: https://www.nperf.com/pt/
- Testar Minha Internet: https://testarminhainternet.com.br/blog/como-reclamar-da-internet-na-anatel/
- Chile: https://www.gtd.cl/vmg · https://www.subtel.gob.cl/subtel-y-empresas-de-telecomunicaciones-anuncian-la-creacion-de-herramienta-para-medir-la-velocidad-de-internet-para-los-usuarios/
- México: https://www.ift.org.mx/comunicacion-y-medios/comunicados-ift/es/en-beneficio-de-los-usuarios-el-ift-presenta-la-herramienta-conoce-tu-velocidad-comunicado-142021-25
- Peru: https://www.osiptel.gob.pe/portal-del-usuario/noticias/osiptel-adecua-reglamento-de-calidad-para-garantizar-el-70-de-velocidad-minima-en-servicio-de-internet-de-banda-ancha/
- Argentina (secundária): https://selectra.com.ar/internet/speedtest

### Medidores oficiais no exterior

- Alemanha: https://www.bundesnetzagentur.de/DE/Vportal/TK/InternetTelefon/Internetgeschwindigkeit/start.html · https://breitbandmessung.de/
- Áustria: https://www.rtr.at/en/tk/netztestfaq_zertifizierte_messung · https://www2.rtr.at/en/tk/netztestfaq_instructions_certified_measurement/Certified_measurement_guide.pdf
- Itália: https://misurainternet.it/info_nemesys/ · https://www.misurainternet.it/
- Tchéquia: https://nettest.ctu.gov.cz/en/CertMeasurement
- Eslovênia: http://akostest.net/en/
- França: https://www.arcep.fr/la-regulation/grands-dossiers-internet-et-numerique/la-mesure-de-la-qualite-de-service-dinternet.html
- Países Baixos: https://www.acm.nl/nl/onderwerpen-telecommunicatie-internet/wat-moet-uw-internetaanbieder-vermelden-over-de-internetsnelheid
- Só em trecho de busca (B): Regulamento UE 2015/2120, art. 4 https://www.legislation.gov.uk/eur/2015/2120/article/4/data.htm · Ofcom https://www.ofcom.org.uk/phones-and-broadband/coverage-and-speeds/codes-of-practice · FCC https://www.fcc.gov/BroadbandData/speed-test-app-faq e https://www.fcc.gov/consumer-governmental-affairs/broadband-labeling · ACCC https://accc.gov.au/consumers/internet-phone/broadband-performance-data/broadband-performance-data-explained · Portugal https://pplware.sapo.pt/networking/net-mede-a-ferramenta-da-anacom-testa-a-sua-ligacao/ · Espanha https://bandaancha.eu/articulos/asi-test-velocidad-oficial-prepara-cnmc-10363 · Eslováquia https://spectator.sme.sk/business/c/slovak-telecoms-regulator-launches-certified-internet-speed-checker-for-public-use

### Apps comerciais e código aberto

- Orb: https://www.orb.net/plans · https://www.orb.net/docs
- PingPlotter: https://www.pingplotter.com/products/
- Net Uptime Monitor: https://netuptimemonitor.com/
- Fing: https://www.fing.com/desktop/ · https://www.fing.com/pricing/
- GlassWire: https://www.glasswire.com/pricing/
- Cloudflare: https://speed.cloudflare.com/about/
- TestMy.net (secundária): https://tinkertry.com/testmynet
- Speedtest Tracker: https://github.com/alexjustesen/speedtest-tracker · https://docs.speedtest-tracker.dev/
- MySpeed: https://github.com/gnmyt/myspeed
- LibreSpeed: https://github.com/librespeed/speedtest
- SmokePing: https://oss.oetiker.ch/smokeping/
- Uptime Kuma: https://github.com/louislam/uptime-kuma
- internet-pi: https://github.com/geerlingguy/internet-pi
- Só em trecho de busca (B): M-Lab https://www.measurementlab.net/tests/ndt · Fast.com https://about.netflix.com/en/news/fast-com-now-measures-latency-and-upload-speed · SpeedOf.Me https://speedof.me/about · bots https://github.com/Hawkbit/squeaky-wheel

### Tecnologia

- Python no Android e iOS: https://peps.python.org/pep-0738/ · https://peps.python.org/pep-0011/ · https://docs.python.org/3/using/android.html · https://www.python.org/downloads/android/ · https://cibuildwheel.pypa.io/en/stable/platforms/
- Wheels: https://pypi.org/pypi/pillow/13.0.0/json · https://pypi.org/pypi/reportlab/json · https://pypi.org/pypi/fpdf2/json
- Flet: https://pypi.org/pypi/flet/1.1.4/json · https://github.com/flet-dev/flet/releases · https://flet.dev/docs/publish/ · https://flet.dev/docs/publish/android/ · https://flet.dev/docs/reference/binary-packages-android-ios · https://pub.dev/packages/serious_python
- BeeWare: https://pypi.org/pypi/toga/0.5.7/json · https://pypi.org/pypi/briefcase/0.4.7/json · https://briefcase.beeware.org/en/stable/reference/platforms/android/gradle.html · https://toga.beeware.org/en/stable/reference/platforms/android.html
- Kivy e python-for-android: https://pypi.org/pypi/Kivy/2.3.2/json · https://github.com/kivy/python-for-android/releases · https://python-for-android.readthedocs.io/en/latest/services.html · https://pypi.org/pypi/buildozer/json
- Qt: https://pypi.org/pypi/PySide6/json · https://doc.qt.io/qtforpython-6/deployment/deployment-pyside6-android-deploy.html
- NiceGUI, pywebview, Textual: https://pypi.org/pypi/nicegui/4.1.0/json · https://pywebview.flowrl.com/guide/installation.html · https://pypi.org/pypi/textual-serve/json · https://github.com/Textualize/textual-web
- Flutter: https://pub.dev/packages/flutter_foreground_task · https://pub.dev/packages/flutter_background_service · https://pub.dev/packages/chaquopy
- Tauri: https://github.com/tauri-apps/tauri/releases · https://v2.tauri.app/develop/sidecar/ · https://github.com/tauri-apps/tauri/issues/9774 · https://pytauri.github.io/pytauri/latest/
- Compose Multiplatform: https://github.com/JetBrains/compose-multiplatform/releases
- Chaquopy: https://chaquo.com/chaquopy/doc/current/versions.html · https://chaquo.com/chaquopy/doc/current/changelog.html · https://chaquo.com/chaquopy/doc/current/android.html · https://github.com/chaquo/chaquopy
- Android e Google Play: https://developer.android.com/develop/background-work/services/fgs/service-types · https://developer.android.com/develop/background-work/services/fgs/timeout · https://developer.android.com/training/monitoring-device-state/doze-standby · https://developer.android.com/develop/background-work/background-tasks/persistent/getting-started/define-work · https://developer.android.com/about/versions/16/behavior-changes-all · https://support.google.com/googleplay/android-developer/answer/13392821 · https://support.google.com/googleplay/android-developer/answer/9888379
- ICMP sem root: https://android.googlesource.com/platform/system/core/+/be341cc348257a07c68bcbfdc526835d49283329 · https://github.com/marsounjan/icmp4a
