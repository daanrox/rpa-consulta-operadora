# Consultar Operadoras

Aplicativo para Windows que descobre a operadora atual de uma lista de números de telefone.

Ele é um RPA (automação de processos): abre o Chrome, acessa a consulta pública de histórico de portabilidade da ABR Telecom, preenche cada número, resolve o captcha por meio do serviço Anti-Captcha e anota o resultado. Tudo o que seria feito à mão, número por número, é feito sozinho.

Consulta usada: https://consultanumero.abrtelecom.com.br/consultanumero/consulta/consultaHistoricoRecenteCtg


![Consultar Operadoras](front_example.png)


## Como funciona

1. Você coloca os números na lista.
2. O app consulta um número de cada vez, sempre no mesmo navegador.
3. De todo o histórico de portabilidade retornado, ele fica com a operadora da data mais recente, que é a operadora atual do número.
4. Se o número nunca foi portado, ele usa a prestadora de origem.
5. O resultado é salvo em `resultado.txt`, uma linha por número.


## Antes de usar

- Windows com o **Google Chrome** instalado.
- Conexão com a internet.
- Uma conta no [Anti-Captcha](https://anti-captcha.com) com saldo. A chave da API deve ser colada no arquivo `chave.txt` (somente a chave, sem espaços ou aspas).


## Arquivos

Todos ficam na mesma pasta do executável.

| Arquivo | Para que serve |
|---|---|
| `ConsultarOperadoras.exe` | O aplicativo |
| `chave.txt` | Chave da API do Anti-Captcha |
| `lista.txt` | Números a consultar, um por linha |
| `resultado.txt` | Resultado das consultas (criado pelo app) |


## Usando o aplicativo

O app tem três abas.

**Consulta**
Mostra quantos números há na lista, quantos já foram consultados e quantos faltam. Os botões **INICIAR** e **PARAR** controlam a execução, e a barra de progresso acompanha o andamento. Ao terminar, o app avisa e continua aberto; a janela do Chrome usada na consulta é fechada automaticamente.

**Lista de números**
Editor da lista. Digite ou cole um número por linha, com DDD (exemplo: `11999998888`). Pontuação, espaços e parênteses são ignorados. Use **Salvar lista** para gravar, **Recarregar** para voltar ao que está salvo e **Limpar lista** para apagar tudo (com confirmação). Ao clicar em INICIAR, o que está na tela já é usado, mesmo sem salvar.

**Resultados**
Tabela com todos os números consultados e suas operadoras, atualizada durante a execução.
- Campo de busca por número ou por operadora.
- Filtro por operadora.
- **Abrir resultado.txt** abre o arquivo no editor de texto.
- **Zerar resultados** apaga o conteúdo do arquivo, com confirmação.


## Formato do resultado

Uma linha por número, no formato `numero|OPERADORA`:

```
31992812273|VIVO
11999998888|TIM S/A
21988887777|OI MÓVEL
```


## Informações importantes

- **Números repetidos:** números que já estão em `resultado.txt` não são consultados de novo, para não gastar saldo do Anti-Captcha. Para refazer uma consulta, zere os resultados.
- **Falhas:** números que deram erro ou vieram sem resposta não são gravados no `resultado.txt`. Ao final, o app lista quais foram. Basta clicar em INICIAR novamente para tentar só os que faltam.
- **Parar:** o botão PARAR encerra a execução depois da consulta em andamento. O que já foi consultado fica salvo.
- **Custo:** cada número consultado utiliza uma resolução de captcha cobrada pelo Anti-Captcha.
- **Chave ausente:** se o `chave.txt` estiver vazio ou não existir, o app avisa ao clicar em INICIAR.


## Tecnologias

Python, Tkinter, Selenium, Anti-Captcha e PyInstaller.

<div> <img align="center" src="https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white"/> <img align="center" src="https://img.shields.io/badge/Tkinter-FFCC00?style=for-the-badge&logo=python&logoColor=black"/> <img align="center" src="https://img.shields.io/badge/Selenium-43B02A?style=for-the-badge&logo=selenium&logoColor=white"/> <img align="center" src="https://img.shields.io/badge/PyInstaller-2C2C2C?style=for-the-badge&logo=python&logoColor=white"/> </div>


## Contato

Dúvidas ou suporte:
- Email: [contato@daanrox.com](mailto:contato@daanrox.com)
- LinkedIn: [Daanrox](https://www.linkedin.com/in/daanrox/)
- Site: [daanrox.com](https://daanrox.com)

---

Desenvolvido por [DAANROX](https://daanrox.com)
