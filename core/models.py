"""
core/models.py – Modelos do NauticSystem

Entidades:
  • Produto          – catálogo de peças / embarcações (NCM, CFOP)
  • ItemRastreado    – unidade física com Nº de Série ou HIN
  • Cliente          – pessoa física ou jurídica
  • Pedido           – cabeçalho do pedido de venda / serviço
  • ItemPedido       – linha do pedido (produto + quantidade)
  • RevisaoMotor     – registro de manutenção / revisão de motor
"""

import uuid

from django.core.validators import MinValueValidator, RegexValidator
from django.db import models
from django.utils import timezone


class TimeStampedModel(models.Model):
    """Mixin abstrato que adiciona campos de auditoria de data/hora."""

    criado_em = models.DateTimeField("Criado em", auto_now_add=True)
    atualizado_em = models.DateTimeField("Atualizado em", auto_now=True)

    class Meta:
        abstract = True


class Produto(TimeStampedModel):
    """
    Catálogo de produtos da SC Náutica.
    Contém os campos fiscais NCM e CFOP obrigatórios para emissão de NF-e.
    """

    class Categoria(models.TextChoices):
        MOTOR_POPA = "MTP", "Motor de Popa"
        BARCO = "BAR", "Barco"
        LANCHA = "LAN", "Lancha"
        CARRETA = "CRT", "Carreta"
        CARRINHO = "CRN", "Carrinho"
        OLEO = "OLE", "Óleo"


    class MarcaMotor(models.TextChoices):
        YAMAHA = "YAMAHA", "Yamaha"
        MERCURY = "MERCURY", "Mercury"
        TOHATSU = "TOHATSU", "Tohatsu"
        HIDEA = "HIDEA", "Hidea"
        SUZUKI = "SUZUKI", "Suzuki"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    codigo = models.CharField(
        "Código interno",
        max_length=30,
        unique=True,
        help_text="Código SKU ou Part Number.",
    )
    descricao = models.CharField("Descrição", max_length=255)
    categoria = models.CharField(
        "Categoria",
        max_length=3,
        choices=Categoria.choices,
        default=Categoria.MOTOR_POPA,
    )

    imagem = models.ImageField(
        "Foto do Produto", 
        upload_to="produtos/", 
        blank=True, 
        null=True
    )
    
    # ---- Campos fiscais ----
    ncm = models.CharField(
        "NCM",
        max_length=10,
        validators=[
            RegexValidator(
                regex=r"^\d{4}\.\d{2}\.\d{2}$",
                message="Formato NCM esperado: 0000.00.00",
            )
        ],
        help_text="Nomenclatura Comum do Mercosul (ex.: 8903.92.00).",
    )
    cfop = models.CharField(
        "CFOP",
        max_length=4,
        validators=[
            RegexValidator(
                regex=r"^\d{4}$",
                message="CFOP deve conter exatamente 4 dígitos.",
            )
        ],
        help_text="Código Fiscal de Operações e Prestações (ex.: 5102).",
    )

    # ---- Valores e estoque ----
    preco_unitario = models.DecimalField(
        "Preço unitário (R$)",
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0)],
    )
    estoque_atual = models.PositiveIntegerField("Estoque atual", default=0)
    estoque_minimo = models.PositiveIntegerField("Estoque mínimo", default=0)

    marca = models.CharField("Marca / Fabricante", max_length=100, blank=True)
    marca_motor = models.CharField(
        "Marca do motor",
        max_length=10,
        choices=MarcaMotor.choices,
        blank=True,
        help_text="Apenas para motores de popa.",
    )
    observacoes = models.TextField("Observações", blank=True)

    ativo = models.BooleanField("Ativo", default=True)

    class Meta:
        ordering = ["descricao"]
        verbose_name = "Produto"
        verbose_name_plural = "Produtos"

    def __str__(self):
        return f"{self.codigo} – {self.descricao}"

    @property
    def estoque_baixo(self):
        """Retorna True se o estoque atual estiver abaixo do mínimo."""
        return self.estoque_atual < self.estoque_minimo


# ──────────────────────────────────────────────
# 2. Item Rastreado (Série / HIN)
# ──────────────────────────────────────────────

class ItemRastreado(TimeStampedModel):
    """
    Unidade física de um Produto que exige rastreabilidade individual.
    Embarcações usam o HIN (Hull Identification Number);
    motores e peças usam Número de Série convencional.
    """

    class Status(models.TextChoices):
        DISPONIVEL = "DISP", "Disponível"
        VENDIDO = "VEND", "Vendido"
        EM_MANUTENCAO = "MANU", "Em manutenção"
        DEVOLVIDO = "DEVO", "Devolvido"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    produto = models.ForeignKey(
        Produto,
        on_delete=models.PROTECT,
        related_name="itens_rastreados",
        verbose_name="Produto",
    )

    numero_serie = models.CharField(
        "Nº de Série",
        max_length=50,
        unique=True,
        help_text="Número de série do fabricante.",
    )
    hin = models.CharField(
        "HIN",
        max_length=14,
        blank=True,
        validators=[
            RegexValidator(
                regex=r"^[A-Z0-9]{12,14}$",
                message="HIN deve conter de 12 a 14 caracteres alfanuméricos maiúsculos.",
            )
        ],
        help_text="Hull Identification Number (somente embarcações).",
    )

    ano_fabricacao = models.PositiveSmallIntegerField(
        "Ano de fabricação", blank=True, null=True
    )
    status = models.CharField(
        "Status",
        max_length=4,
        choices=Status.choices,
        default=Status.DISPONIVEL,
    )

    localizacao = models.CharField(
        "Localização / Pátio", max_length=100, blank=True
    )
    observacoes = models.TextField("Observações", blank=True)

    class Meta:
        ordering = ["-criado_em"]
        verbose_name = "Item rastreado"
        verbose_name_plural = "Itens rastreados"

    def __str__(self):
        label = self.hin if self.hin else self.numero_serie
        return f"{self.produto.codigo} › {label}"


# ──────────────────────────────────────────────
# 3. Cliente
# ──────────────────────────────────────────────

class Cliente(TimeStampedModel):
    """
    Cliente (pessoa física ou jurídica).
    O campo `documento` armazena CPF ou CNPJ conforme o tipo.
    """

    class TipoPessoa(models.TextChoices):
        FISICA = "PF", "Pessoa Física"
        JURIDICA = "PJ", "Pessoa Jurídica"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    tipo = models.CharField(
        "Tipo de pessoa",
        max_length=2,
        choices=TipoPessoa.choices,
        default=TipoPessoa.FISICA,
    )
    nome = models.CharField("Nome / Razão Social", max_length=200)
    documento = models.CharField(
        "CPF / CNPJ",
        max_length=18,
        unique=True,
        help_text="Formato: 000.000.000-00 ou 00.000.000/0000-00.",
    )
    inscricao_estadual = models.CharField(
        "Inscrição Estadual", max_length=20, blank=True
    )

    # ---- Contato ----
    email = models.EmailField("E-mail", blank=True)
    telefone = models.CharField("Telefone", max_length=20, blank=True)

    # ---- Endereço ----
    logradouro = models.CharField("Logradouro", max_length=255, blank=True)
    numero = models.CharField("Número", max_length=10, blank=True)
    complemento = models.CharField("Complemento", max_length=100, blank=True)
    bairro = models.CharField("Bairro", max_length=100, blank=True)
    cidade = models.CharField("Cidade", max_length=100, blank=True)
    uf = models.CharField(
        "UF",
        max_length=2,
        blank=True,
        validators=[
            RegexValidator(
                regex=r"^[A-Z]{2}$",
                message="UF deve conter 2 letras maiúsculas.",
            )
        ],
    )
    cep = models.CharField(
        "CEP",
        max_length=9,
        blank=True,
        validators=[
            RegexValidator(
                regex=r"^\d{5}-?\d{3}$",
                message="CEP deve seguir o formato 00000-000.",
            )
        ],
    )

    observacoes = models.TextField("Observações", blank=True)
    ativo = models.BooleanField("Ativo", default=True)

    class Meta:
        ordering = ["nome"]
        verbose_name = "Cliente"
        verbose_name_plural = "Clientes"

    def __str__(self):
        return f"{self.nome} ({self.documento})"


# ──────────────────────────────────────────────
# 4. Pedido (cabeçalho)
# ──────────────────────────────────────────────

class Pedido(TimeStampedModel):
    """
    Cabeçalho do pedido de venda ou ordem de serviço.
    O total é calculado a partir dos itens vinculados.
    """

    class Status(models.TextChoices):
        RASCUNHO = "RASC", "Rascunho"
        PENDENTE = "PEND", "Pendente"
        APROVADO = "APRO", "Aprovado"
        FATURADO = "FATU", "Faturado"
        CANCELADO = "CANC", "Cancelado"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    numero = models.PositiveIntegerField(
        "Nº do pedido", unique=True, editable=False
    )
    cliente = models.ForeignKey(
        Cliente,
        on_delete=models.PROTECT,
        related_name="pedidos",
        verbose_name="Cliente",
    )
    data_pedido = models.DateField("Data do pedido", default=timezone.now)
    data_entrega_prevista = models.DateField(
        "Previsão de entrega", blank=True, null=True
    )
    status = models.CharField(
        "Status",
        max_length=4,
        choices=Status.choices,
        default=Status.RASCUNHO,
    )

    desconto_percentual = models.DecimalField(
        "Desconto (%)",
        max_digits=5,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)],
    )
    observacoes = models.TextField("Observações", blank=True)

    class Meta:
        ordering = ["-numero"]
        verbose_name = "Pedido"
        verbose_name_plural = "Pedidos"

    def __str__(self):
        return f"Pedido #{self.numero} – {self.cliente.nome}"

    def save(self, *args, **kwargs):
        """Gera automaticamente o próximo número sequencial do pedido."""
        if not self.numero:
            ultimo = Pedido.objects.order_by("-numero").values_list(
                "numero", flat=True
            ).first()
            self.numero = (ultimo or 0) + 1
        super().save(*args, **kwargs)

    @property
    def subtotal(self):
        """Soma dos totais de cada item do pedido."""
        return sum(item.total_linha for item in self.itens.all())

    @property
    def total(self):
        """Subtotal menos o desconto percentual aplicado."""
        return self.subtotal * (1 - self.desconto_percentual / 100)


# ──────────────────────────────────────────────
# 5. Item do Pedido (linha)
# ──────────────────────────────────────────────

class ItemPedido(TimeStampedModel):
    """Linha de um pedido – vincula um Produto (e opcionalmente um
    ItemRastreado) a uma quantidade e preço praticado."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    pedido = models.ForeignKey(
        Pedido,
        on_delete=models.CASCADE,
        related_name="itens",
        verbose_name="Pedido",
    )
    produto = models.ForeignKey(
        Produto,
        on_delete=models.PROTECT,
        related_name="itens_pedido",
        verbose_name="Produto",
    )
    item_rastreado = models.ForeignKey(
        ItemRastreado,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="itens_pedido",
        verbose_name="Item rastreado",
        help_text="Vincule para itens que exigem rastreabilidade (série / HIN).",
    )

    quantidade = models.PositiveIntegerField(
        "Quantidade",
        default=1,
        validators=[MinValueValidator(1)],
    )
    preco_unitario = models.DecimalField(
        "Preço unitário (R$)",
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0)],
    )

    class Meta:
        ordering = ["criado_em"]
        verbose_name = "Item do pedido"
        verbose_name_plural = "Itens do pedido"

    def __str__(self):
        return f"{self.produto.codigo} × {self.quantidade}"

    @property
    def total_linha(self):
        """Preço unitário × quantidade."""
        return self.preco_unitario * self.quantidade


# ──────────────────────────────────────────────
# 6. Revisão de Motor
# ──────────────────────────────────────────────

class RevisaoMotor(TimeStampedModel):
    """
    Registro de manutenção / revisão periódica de um motor rastreado.
    Permite acompanhar horímetro, peças trocadas e custo total.
    """

    class TipoRevisao(models.TextChoices):
        PREVENTIVA = "PREV", "Preventiva"
        CORRETIVA = "CORR", "Corretiva"
        GARANTIA = "GARA", "Garantia"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    motor = models.ForeignKey(
        ItemRastreado,
        on_delete=models.PROTECT,
        related_name="revisoes",
        verbose_name="Motor (item rastreado)",
        limit_choices_to={"produto__categoria": Produto.Categoria.MOTOR_POPA},
        help_text="Selecione o motor (item rastreado com categoria 'Motor de Popa').",
    )
    cliente = models.ForeignKey(
        Cliente,
        on_delete=models.PROTECT,
        related_name="revisoes_motor",
        verbose_name="Cliente / Proprietário",
    )

    tipo = models.CharField(
        "Tipo de revisão",
        max_length=4,
        choices=TipoRevisao.choices,
        default=TipoRevisao.PREVENTIVA,
    )
    data_entrada = models.DateField("Data de entrada", default=timezone.now)
    data_saida = models.DateField("Data de saída", blank=True, null=True)

    horimetro_entrada = models.PositiveIntegerField(
        "Horímetro na entrada (h)", default=0
    )
    horimetro_saida = models.PositiveIntegerField(
        "Horímetro na saída (h)", blank=True, null=True
    )

    descricao_servico = models.TextField(
        "Descrição do serviço realizado"
    )
    pecas_utilizadas = models.ManyToManyField(
        Produto,
        blank=True,
        related_name="usado_em_revisoes",
        verbose_name="Peças utilizadas",
        help_text="Peças e insumos consumidos nesta revisão.",
    )

    custo_mao_de_obra = models.DecimalField(
        "Custo mão de obra (R$)",
        max_digits=10,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)],
    )
    custo_pecas = models.DecimalField(
        "Custo peças (R$)",
        max_digits=10,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)],
    )

    responsavel = models.CharField(
        "Técnico responsável", max_length=150, blank=True
    )
    observacoes = models.TextField("Observações", blank=True)

    class Meta:
        ordering = ["-data_entrada"]
        verbose_name = "Revisão de motor"
        verbose_name_plural = "Revisões de motores"

    def __str__(self):
        return f"Revisão {self.get_tipo_display()} – {self.motor} ({self.data_entrada})"

    @property
    def custo_total(self):
        """Soma da mão de obra com o custo de peças."""
        return self.custo_mao_de_obra + self.custo_pecas

    @property
    def concluida(self):
        """Revisão está concluída se possuir data de saída."""
        return self.data_saida is not None