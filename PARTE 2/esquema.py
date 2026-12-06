"""
esquema.py - Projeto lógico da Parte 2: como cada tabela do PostgreSQL virou
uma coleção do MongoDB, com as restrições de cada uma.

Regras do mapeamento:
  - cada tabela de entidade vira uma coleção, com os mesmos nomes de campos;
  - chave primária simples -> _id; chave primária composta -> índice único composto;
  - UNIQUE -> índice único (parcial quando a coluna aceita NULL, como no SQL);
  - NOT NULL -> campo em "required" e tipo sem "null";
  - domínio (tipo, VARCHAR(n), ENUM, CHECK) -> validador $jsonSchema;
  - leciona e cursa (associações sem vida própria) -> listas dentro de turmas;
  - chaves estrangeiras -> o MongoDB não tem; estão em CHAVES_ESTRANGEIRAS
    e são garantidas pelo programa (regras.py).
"""

FORMACAO = ["Graduação", "Especialização", "Mestrado", "Doutorado"]
JORNADA = ["20h", "40h", "DE"]
GRAU = ["Bacharelado", "Licenciatura Plena"]
NIVEL = ["Graduação", "Mestrado", "Doutorado", "Lato"]
TURNO = ["Matutino", "Vespertino", "Noturno", "Turno Indefinido"]
STATUS = ["Ativo", "Cancelada", "Formando", "Graduado"]


def texto(maximo=None, nulo=True, padrao=None):
    """VARCHAR(maximo). nulo=False equivale a NOT NULL."""
    regra = {"bsonType": ["string", "null"] if nulo else "string"}
    if maximo:
        regra["maxLength"] = maximo
    if padrao:
        regra["pattern"] = padrao
    return regra


def inteiro(nulo=True, minimo=None, maximo=None, maximo_exclusivo=False):
    regra = {"bsonType": ["int", "long", "null"] if nulo else ["int", "long"]}
    if minimo is not None:
        regra["minimum"] = minimo
    if maximo is not None:
        regra["maximum"] = maximo
        if maximo_exclusivo:
            regra["exclusiveMaximum"] = True
    return regra


def numero(nulo=True, maior_que=None):
    """REAL/FLOAT. 'maior_que' reproduz um CHECK (campo > valor)."""
    tipos = ["double", "int", "long", "decimal"]
    regra = {"bsonType": tipos + ["null"] if nulo else tipos}
    if maior_que is not None:
        regra["minimum"] = maior_que
        regra["exclusiveMinimum"] = True
    return regra


def data():
    return {"bsonType": ["date", "null"]}


def opcoes(valores, nulo=True):
    """Tipo ENUM: só aceita os valores da lista."""
    return {"enum": list(valores) + ([None] if nulo else [])}


def lista_de_textos():
    """VARCHAR[] (array do PostgreSQL)."""
    return {"bsonType": ["array", "null"], "items": {"bsonType": "string"}}


def object_id():
    """_id gerado pelo MongoDB, para tabelas cuja chave primária é composta."""
    return {"bsonType": "objectId"}


def documento(obrigatorios, propriedades):
    """Validador da coleção. additionalProperties=False: o documento só pode
    ter os campos da tabela, como uma linha do PostgreSQL."""
    return {"$jsonSchema": {
        "bsonType": "object",
        "required": obrigatorios,
        "additionalProperties": False,
        "properties": propriedades,
    }}


def unico(nome, campos, parcial=None):
    """Índice único (chave primária composta ou UNIQUE).

    'parcial' = campos que aceitam NULL e o tipo deles. Só entram no índice os
    documentos com esses campos preenchidos, como no UNIQUE do SQL, que não
    compara NULLs entre si.
    """
    opcoes_indice = {"name": nome, "unique": True}
    if parcial:
        opcoes_indice["partialFilterExpression"] = {c: {"$type": t} for c, t in parcial.items()}
    return ([(c, 1) for c in campos], opcoes_indice)


COLECOES = {
    "usuarios": {
        "tabelas": "usuario",
        "validador": documento(["_id", "nome"], {
            "_id": texto(13, nulo=False, padrao="^[0-9]+$"),   
            "nome": texto(100, nulo=False),                    
            "data_nascimento": data(),
            "email": lista_de_textos(),
            "telefone": lista_de_textos(),
            "login": texto(45),                                
            "senha": texto(32),
        }),
        "indices": [unico("usuario_login_key", ["login"], parcial={"login": "string"})],
    },
    "professores": {
        "tabelas": "professor",
        "validador": documento(["_id"], {
            "_id": texto(7, nulo=False),                       
            "cpf": texto(13),                                  
            "departamento": texto(5),                          
            "formacao": opcoes(FORMACAO),
            "data_admissao": data(),
            "tipo_jornada_trabalho": opcoes(JORNADA),
            "salario": numero(),
        }),
        "indices": [unico("professor_cpf_key", ["cpf"], parcial={"cpf": "string"})],
    },
    "departamentos": {
        "tabelas": "departamento",
        "validador": documento(["_id", "nome"], {
            "_id": texto(5, nulo=False),                       
            "nome": texto(50, nulo=False),
            "chefe": texto(7),                                 
            "orcamento": numero(maior_que=0),                  
            "comissal": numero(),
        }),
        "indices": [],
    },
    "cursos": {
        "tabelas": "curso",
        "validador": documento(["_id", "nome", "turno"], {
            "_id": inteiro(nulo=False),                        
            "nome": texto(100, nulo=False),
            "grau": opcoes(GRAU),
            "turno": opcoes(TURNO, nulo=False),                
            "campus": texto(100),
            "nivel": opcoes(NIVEL),
        }),
        "indices": [unico("uq_curso", ["nome", "turno", "campus", "nivel"],
                          parcial={"campus": "string", "nivel": "string"})],
    },
    "estudantes": {
        "tabelas": "estudante",
        "validador": documento(["_id"], {
            "_id": texto(7, nulo=False),                       
            "cpf": texto(13),                                  
            "mc": inteiro(minimo=-99, maximo=99),              
            "ano_ingresso": inteiro(),
        }),
        "indices": [unico("uq_cpf", ["cpf"], parcial={"cpf": "string"})],
    },
    "vinculos": {
        "tabelas": "vinculo",
        "validador": documento(["_id"], {
            "_id": inteiro(nulo=False),                        
            "mat_estudante": texto(7),                         
            "curso": inteiro(),                                
            "data_entrada": data(),
            "status": opcoes(STATUS),
            "data_saida": data(),
        }),
        "indices": [],
    },
    "projetos": {
        "tabelas": "projeto",
        "validador": documento(["_id"], {
            "_id": inteiro(nulo=False),                        
            "descricao": texto(),
        }),
        "indices": [],
    },
    "planos": {
        "tabelas": "plano",
        "validador": documento(["_id", "mat_estudante", "ano"], {
            "_id": object_id(),
            "id_projeto": inteiro(),                    
            "mat_professor": texto(7),                    
            "mat_estudante": texto(7, nulo=False),       
            "ano": inteiro(nulo=False),                       
        }),
        "indices": [unico("pk_plano", ["mat_estudante", "ano"])],
    },
    "disciplinas": {
        "tabelas": "disciplina",
        "validador": documento(["_id", "nome"], {
            "_id": texto(8, nulo=False),                       
            "nome": texto(40, nulo=False),
            "pre_req": texto(8),                             
            "creditos": inteiro(minimo=1, maximo=12, maximo_exclusivo=True),  
            "depto_responsavel": texto(5),                 
        }),
        "indices": [],
    },
    "semestres": {
        "tabelas": "semestre",
        "validador": documento(["_id", "ano", "semestre"], {
            "_id": object_id(),
            "ano": inteiro(nulo=False),                    
            "semestre": inteiro(nulo=False),                  
            "data_inicio": data(),
            "data_fom": data(),                             
        }),
        "indices": [unico("pk_semestre", ["ano", "semestre"])],
    },
    "salas": {
        "tabelas": "sala",
        "validador": documento(["_id"], {
            "_id": inteiro(nulo=False),                       
            "descricao": texto(),
        }),
        "indices": [],
    },
    "horarios": {
        "tabelas": "horario",
        "validador": documento(["_id", "dia", "slot"], {
            "_id": inteiro(nulo=False),                      
            "dia": texto(15, nulo=False),
            "slot": inteiro(nulo=False),
        }),
        "indices": [],
    },
    "turmas": {
        "tabelas": "turma + leciona + cursa",
        "validador": documento(["_id", "cod_disc", "professores", "alunos"], {
            "_id": inteiro(nulo=False),                     
            "cod_disc": texto(8, nulo=False),                
            "numero": inteiro(),
            "ano": inteiro(),                                
            "semestre": inteiro(),
            "professores": {"bsonType": "array", "uniqueItems": True,
                            "items": texto(7, nulo=False)},
            "alunos": {"bsonType": "array", "items": {
                "bsonType": "object",
                "required": ["mat_estudante"],
                "additionalProperties": False,
                "properties": {"mat_estudante": texto(7, nulo=False), "nota": numero()},
            }},
        }),
        "indices": [unico("uq_turma", ["cod_disc", "numero", "semestre", "ano"],
                          parcial={"numero": "number", "semestre": "number", "ano": "number"})],
    },
    "alocacoes": {
        "tabelas": "alocacao",
        "validador": documento(["_id", "id_turma", "id_horario"], {
            "_id": object_id(),
            "id_turma": inteiro(nulo=False),
            "id_horario": inteiro(nulo=False),
            "id_sala": inteiro(),
        }),
        "indices": [unico("pk_alocacao", ["id_turma", "id_horario"]),
                    unico("uq_alocacao", ["id_horario", "id_sala"], parcial={"id_sala": "number"})],
    },
}

CONTADORES = "contadores"

CHAVES_ESTRANGEIRAS = [
    {"colecao": "professores", "campo": "cpf", "referencia": "usuarios", "ao_remover": "SET NULL"},
    {"colecao": "professores", "campo": "departamento", "referencia": "departamentos", "ao_remover": "SET NULL"},
    {"colecao": "departamentos", "campo": "chefe", "referencia": "professores", "ao_remover": "SET NULL"},
    {"colecao": "estudantes", "campo": "cpf", "referencia": "usuarios", "ao_remover": "SET NULL"},
    {"colecao": "vinculos", "campo": "mat_estudante", "referencia": "estudantes", "ao_remover": "SET NULL"},
    {"colecao": "vinculos", "campo": "curso", "referencia": "cursos", "ao_remover": "SET NULL"},
    {"colecao": "planos", "campo": "id_projeto", "referencia": "projetos", "ao_remover": "CASCADE"},
    {"colecao": "planos", "campo": "mat_professor", "referencia": "professores", "ao_remover": "SET NULL"},
    {"colecao": "planos", "campo": "mat_estudante", "referencia": "estudantes", "ao_remover": "SET NULL (recusado: faz parte da chave)"},
    {"colecao": "disciplinas", "campo": "pre_req", "referencia": "disciplinas", "ao_remover": "SET NULL"},
    {"colecao": "disciplinas", "campo": "depto_responsavel", "referencia": "departamentos", "ao_remover": "SET NULL"},
    {"colecao": "turmas", "campo": "cod_disc", "referencia": "disciplinas", "ao_remover": "CASCADE"},
    {"colecao": "turmas", "campo": "professores", "referencia": "professores", "ao_remover": "CASCADE", "lista": "professores"},
    {"colecao": "turmas", "campo": "alunos.mat_estudante", "referencia": "estudantes", "ao_remover": "CASCADE", "lista": "alunos"},
]


def criar_colecoes(db):
    """Apaga e recria todas as coleções, com validadores e índices."""
    for nome, info in COLECOES.items():
        db.drop_collection(nome)
        db.create_collection(nome, validator=info["validador"])
        for campos, opcoes_indice in info["indices"]:
            db[nome].create_index(campos, **opcoes_indice)
    db.drop_collection(CONTADORES)
    db.create_collection(CONTADORES)
