# Mercado Controle

Sistema web simples para controle de estoque de pequenos mercados. O projeto foi pensado como um MVP acadêmico: permite cadastrar produtos, consultar quantidades, registrar entradas e saídas e acompanhar alertas de estoque baixo.

## Funcionalidades

- Login para acesso ao sistema.
- Cadastro, edição, consulta e exclusão de produtos.
- Pesquisa de produtos pelo nome.
- Registro de entradas e saídas de estoque.
- Bloqueio de saída maior que a quantidade disponível.
- Alertas quando a quantidade fica igual ou abaixo do estoque mínimo.
- Banco de dados SQLite criado automaticamente.

## Tecnologias

- Python 3
- Flask
- SQLite
- HTML e CSS

## Como executar

É necessário ter o Python 3 instalado.

1. Baixe ou clone este repositório.
2. Abra o terminal na pasta do projeto.
3. Crie um ambiente virtual:

   ```bash
   python -m venv .venv
   ```

4. Ative o ambiente virtual.

   Windows:

   ```bash
   .venv\\Scripts\\activate
   ```

   Linux ou macOS:

   ```bash
   source .venv/bin/activate
   ```

5. Instale as dependências:

   ```bash
   pip install -r requirements.txt
   ```

6. Inicie a aplicação:

   ```bash
   python app.py
   ```

7. Acesse `http://127.0.0.1:5000` no navegador.

Na primeira execução, o banco `mercado.db` é criado automaticamente com alguns produtos de exemplo e um usuário inicial.

## Primeiro acesso

- Usuário: `admin`
- Senha: `admin123`

Altere a senha e a chave secreta antes de utilizar o sistema fora do ambiente de teste. Para definir uma chave própria, configure a variável de ambiente `SECRET_KEY`.

## Estrutura do projeto

```text
mercado-controle/
├── app.py
├── requirements.txt
├── README.md
├── .gitignore
├── mercado.db            # criado automaticamente, não enviado ao GitHub
├── static/
│   └── css/
│       └── style.css
└── templates/
    ├── base.html
    ├── login.html
    ├── index.html
    ├── products.html
    ├── product_form.html
    ├── alerts.html
    ├── movements.html
    └── 404.html
```

## Observações

Este projeto é uma versão inicial para fins de estudo e validação do MVP. Antes de disponibilizar publicamente em um servidor, é necessário configurar uma chave secreta forte, trocar as credenciais iniciais, utilizar HTTPS e revisar as configurações de produção.
