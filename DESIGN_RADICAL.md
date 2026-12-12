# Redesign radical: Treino de Tática

## 1. Direção criativa

O aplicativo deve deixar de parecer um painel administrativo de xadrez e passar a parecer um **jogo de aprendizagem diário**. A referência visual é a linguagem do Duolingo: caminhos claros, cores fortes, elementos arredondados, feedback alegre e progresso sempre visível.

O redesign não altera regras, banco de dados, currículo ou fluxo lógico. Ele muda a forma como essas informações são apresentadas e como o usuário navega entre elas.

### Principios

- **Uma ação principal por tela.**
- **Progresso visível em todo momento.**
- **Aprendizagem em pequenos passos.**
- **Feedback imediato, claro e sem punição agressiva.**
- **Cores com função, não apenas decoração.**
- **Desktop-first, mas com layout responsivo.**

### Referência visual

A imagem enviada inspira:

- trilha vertical com etapas circulares;
- destaque forte no próximo passo;
- progressão visual contínua;
- ícones simples e reconhecíveis;
- sensação de movimento e conquista.

O resultado deve manter essa energia, mas usar uma identidade própria, evitando copiar diretamente a marca ou os elementos gráficos do Duolingo.

---

## 2. Nova identidade visual

### Nome visual

Usar **Treino de Tática** como nome principal, com uma assinatura curta como **“Um lance por vez.”** na tela inicial.

### Paleta principal

| Função | Cor | Uso |
|---|---|---|
| Fundo | `#F7F8FC` | Fundo geral claro |
| Superfície | `#FFFFFF` | Cards e painéis |
| Texto principal | `#24324A` | Títulos e conteúdo |
| Texto secundário | `#667085` | Metadados e ajuda |
| Azul ação | `#4A6CF7` | Botões principais e foco |
| Verde sucesso | `#35C98A` | Acertos e lições concluídas |
| Amarelo XP | `#FFC857` | XP, recompensas e destaques |
| Rosa revisão | `#FF6B8A` | Revisão e erros |
| Roxo unidade | `#865DFF` | Unidade atual e elementos especiais |
| Bloqueado | `#D7DCE8` | Estados indisponíveis |

Manter um tema escuro equivalente, preservando o contraste mínimo WCAG AA. O tema claro passa a ser o padrão.

### Tipografia

- Título: fonte arredondada ou sem serifa, peso 800.
- Corpo: fonte sem serifa, peso 400–600.
- Números de XP e progresso: peso 800.
- Evitar fontes externas para não depender de instalação adicional.

### Formas

- Cantos arredondados de 16–24 px.
- Botões com altura mínima de 44 px.
- Sombras suaves e discretas.
- Ícones sólidos ou desenhados com linha grossa.
- Bordas de 2 px em estados selecionados e focados.

---

## 3. Estrutura geral da aplicação

Substituir a tela única com listas e botões pela seguinte arquitetura:

```text
┌─────────────────────────────────────────────────────────┐
│ Logo       XP  •  Sequência  •  Perfil       Configuração│
├──────────────┬──────────────────────────────────────────┤
│              │                                          │
│  Navegação   │        Conteúdo da tela                  │
│              │                                          │
│  Trilha      │                                          │
│  Revisão     │                                          │
│  Estatísticas│                                          │
│              │                                          │
└──────────────┴──────────────────────────────────────────┘
```

### Barra lateral

- largura fixa de 220 px;
- logo e nome do app no topo;
- itens com ícones e texto;
- item ativo com fundo azul claro e indicador lateral;
- XP, sequência e nível em card próprio;
- configurações na parte inferior.

Em telas menores, a barra lateral pode virar uma barra superior compacta.

---

## 4. Tela inicial: trilha

### Cabeçalho

Exibir:

- saudação: **“Vamos treinar?”**;
- texto curto baseado no estado do usuário;
- nível atual;
- barra de progresso para o próximo nível;
- sequência de dias com ícone de chama.

Exemplo:

> **Nível 4 — 180 / 300 XP**  
> Continue hoje para manter sua sequência de 5 dias.

### Caminho de aprendizagem

Cada unidade será apresentada como um bloco com:

- título da unidade;
- progresso `n/4`;
- descrição curta;
- lista vertical de lições conectadas por uma linha.

As lições serão círculos grandes:

| Estado | Aparência |
|---|---|
| Concluída | círculo verde, ícone de check |
| Atual | círculo azul pulsante, etiqueta `CONTINUAR` |
| Disponível | círculo branco com borda azul |
| Bloqueada | círculo cinza com cadeado |
| Em andamento | círculo azul com percentual |

O próximo botão deve ocupar o centro visual da tela e ter uma sombra maior. Os demais estados devem ficar visualmente menos destacados.

### Conteúdo das unidades

1. **Fundamentos táticos**
2. **Combinações**
3. **Sacrifícios**
4. **Xeque-mate**

Cada lição deve mostrar seu nome abaixo do círculo. O estado atual não deve depender apenas da cor: usar texto, ícone e contraste.

### Cartões de ação rápida

Ao lado da trilha, mostrar dois cards:

- **Revisar erros**: quantidade pendente e botão para iniciar;
- **Base Lichess**: estado da importação e botão para escolher arquivo.

Quando não houver base importada, esse card deve ser o principal destaque da tela.

---

## 5. Tela de exercício

### Layout

```text
┌─────────────────────────────────────────────────────────┐
│ ← Sair      ████████░░  6/10       XP  •  Sequência     │
├───────────────────────────────┬─────────────────────────┤
│                               │                         │
│                               │  Tema da lição          │
│          Tabuleiro            │  Brancas jogam          │
│                               │                         │
│                               │  Instrução              │
│                               │  Feedback               │
│                               │                         │
│                               │  [Pular]                │
└───────────────────────────────┴─────────────────────────┘
```

### Cabeçalho do exercício

- botão `Voltar à trilha` com confirmação quando houver progresso;
- progresso da lição em barra grossa;
- contador `Exercício 3 de 10`;
- XP e sequência em formato compacto.

### Tabuleiro

- aumentar o tabuleiro para ocupar o foco;
- usar bordas arredondadas e sombra leve;
- manter a orientação conforme o jogador;
- destacar a última jogada em amarelo suave;
- mostrar destinos legais com círculos;
- usar casas mais claras e contrastadas;
- adicionar animação curta ao mover uma peça.

Não alterar a lógica de cliques, promoção ou validação.

### Painel lateral

O painel deve apresentar, nesta ordem:

1. nome da lição;
2. situação: **Brancas jogam** ou **Pretas jogam**;
3. instrução curta;
4. feedback atual;
5. ação secundária **Pular**.

### Estados de feedback

| Estado | Cor | Mensagem |
|---|---|---|
| Esperando lance | Azul | “Encontre o melhor lance.” |
| Lance correto parcial | Azul/verde | “Correto. Continue.” |
| Acerto completo | Verde | “Perfeito! +10 XP” |
| Acerto com erro | Amarelo | “Resolvido! +4 XP” |
| Lance incorreto | Rosa | “Não é esse lance. Observe a posição.” |
| Lance adversário | Roxo | “O adversário está jogando...” |

O feedback não deve aparecer como texto isolado. Deve ocupar uma faixa colorida no rodapé do painel, com ícone e animação curta.

### Botão de continuação

Quando o exercício estiver resolvido, trocar o botão `Pular` por:

> **Continuar**

O botão deve ocupar toda a largura do painel e usar verde. A ação só fica disponível após o resultado ser registrado.

---

## 6. Tela de resultado da lição

Substituir o `QMessageBox` final por uma tela dedicada.

### Resultado aprovado

- animação de celebração simples;
- título **“Lição concluída!”**;
- progresso `8 de 10 acertos`;
- XP ganho;
- próxima lição desbloqueada;
- botão principal **“Continuar jornada”**;
- botão secundário **“Revisar resultado”**.

### Resultado não aprovado

- tom encorajador, sem vermelho agressivo;
- título **“Quase lá!”**;
- mensagem: **“Você precisa de 8 acertos. Tente novamente.”**;
- mostrar quantidade de acertos;
- botão principal **“Tentar novamente”**;
- botão secundário **“Voltar à trilha”**.

---

## 7. Revisão

A revisão deve parecer uma modalidade própria, não uma lição comum.

- fundo rosa claro;
- cabeçalho **“Revisão inteligente”**;
- mostrar quantidade de exercícios pendentes;
- explicar que a revisão não altera o desbloqueio;
- usar o mesmo componente de exercício;
- ao finalizar, mostrar **“Revisão concluída”** e quantidade corrigida.

---

## 8. Estatísticas

Substituir o texto longo por cards visuais:

- **Exercícios resolvidos**
- **Precisão de primeira**
- **Lições concluídas**
- **Unidades completas**
- **Sequência atual**
- **XP total**

Cada card deve ter ícone, número grande e uma breve descrição.

Adicionar uma seção por tema:

- nome do tema;
- precisão;
- quantidade resolvida;
- barra de progresso.

Não mudar os cálculos existentes; apenas mudar a apresentação.

---

## 9. Configurações

Organizar em seções:

- **Aparência**: tema claro/escuro;
- **Dados**: caminho do banco e base importada;
- **Progresso**: botão para zerar;
- **Sobre**: versão do aplicativo.

Usar cards separados e botões secundários. O botão **Zerar progresso** deve ser vermelho apenas no estado de confirmação, evitando destaque permanente.

---

## 10. Componentes Qt a criar

O redesign pode ser implementado mantendo `Janela`, `Tabuleiro` e a lógica atual, mas criando componentes visuais reutilizáveis:

- `Card`
- `BotaoPrimario`
- `BotaoSecundario`
- `ProgressoCircular`
- `BarraProgresso`
- `BadgeEstado`
- `CardEstatistica`
- `CartaoLicao`
- `PainelFeedback`
- `CabecalhoTela`
- `NavegacaoLateral`

### Objetos Qt sugeridos

- usar `QFrame` para cards;
- usar `QLabel` para ícones, números e textos;
- usar `QPushButton` para ações;
- usar `QProgressBar` para barras;
- usar `QStackedWidget` para telas;
- usar `QScrollArea` para a trilha;
- usar `QHBoxLayout` e `QVBoxLayout` para composição;
- usar `QPropertyAnimation` apenas para estados simples e sem prejudicar desempenho.

---

## 11. Estados e conteúdo obrigatório

Todo estado existente precisa continuar visível:

- lição concluída;
- lição bloqueada;
- lição disponível;
- lição em andamento;
- base sem exercícios suficientes;
- base não escolhida;
- progresso não salvo;
- revisão pendente;
- tema claro ou escuro;
- erro ao abrir arquivo;
- erro ao salvar banco;
- confirmação antes de zerar progresso.

Estados de erro devem usar texto explícito e ação de recuperação. Não usar apenas cor.

---

## 12. Plano de implementação

### Fase 1: Fundação visual

- criar nova paleta em `tatica/temas.py`;
- ampliar os estilos QSS;
- adicionar estilos para cards, badges, estados e navegação;
- manter os testes de contraste WCAG AA.

### Fase 2: Estrutura da tela

- criar a navegação lateral;
- transformar `self.trilha` em uma tela de percurso;
- separar cabeçalho, conteúdo e cards laterais;
- manter `QStackedWidget`.

### Fase 3: Trilha

- substituir os botões lineares por componentes de lição;
- criar estados visualmente distintos;
- conectar cada lição ao método `iniciar`;
- preservar o desbloqueio existente.

### Fase 4: Exercício

- reorganizar tabuleiro e painel;
- criar painel de feedback;
- ajustar progresso e ações;
- adicionar animações discretas.

### Fase 5: Resultados e telas secundárias

- criar tela de resultado;
- redesenhar revisão;
- transformar estatísticas em cards;
- reorganizar configurações.

### Fase 6: Validação

- testar todos os fluxos existentes;
- testar temas claro e escuro;
- validar contraste;
- validar redimensionamento;
- validar estados vazios e com erro;
- executar todos os testes atuais.

---

## 13. Critérios de aceite

- O usuário identifica imediatamente a próxima lição.
- O progresso aparece sem depender de leitura extensa.
- O tabuleiro permanece o foco durante o exercício.
- Feedback correto, incorreto e concluído são visualmente diferentes.
- Estados bloqueados continuam claros e acessíveis.
- Nenhuma regra de currículo, XP, revisão ou banco é alterada.
- O tema escuro mantém contraste mínimo AA.
- A aplicação continua funcionando em janela mínima de 900 × 640.
- Todos os testes existentes passam após a implementação.

---

## 14. Resultado esperado

A interface final deve transmitir:

- **energia**;
- **progresso contínuo**;
- **conquista frequente**;
- **clareza**;
- **identidade própria**;
- **foco no aprendizado**.

O aplicativo deixa de parecer uma ferramenta técnica e passa a parecer uma jornada diária de treino tático.
