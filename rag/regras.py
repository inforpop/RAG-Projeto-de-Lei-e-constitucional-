"""Regras de controle preventivo de constitucionalidade.

Cada regra procura, no texto normativo do projeto, redações que costumam gerar
inconstitucionalidade formal (competência, iniciativa, espécie legislativa) ou
material (direitos e limites constitucionais). O resultado é um INDÍCIO para
revisão humana, nunca uma decisão.

Os padrões são aplicados ao texto em minúsculas e sem acentos.
Gravidade: 3 = alta, 2 = média, 1 = baixa.
"""
import re
from dataclasses import dataclass
from typing import Callable, Optional

from .texto import normalizar

EXEC = r"(poder executivo|chefe do (poder )?executivo|prefeit[oa]( municipal)?|governador[a]?|presidente da republica)"
NEGACAO = re.compile(
    r"(\bvedad[oa]s?|\bproibid[oa]s?|\bproibe|\bveda\b|\bnao (sera|serao|havera|se|podera|poderao|e|sao)\b|"
    r"\binadmissive\w+|\bimpedir|\bcoibir|\bcombat\w+|\bprevenir|\bprevencao|\berradica\w+|\bcontra a\b|"
    r"\bsem prejuizo d)[^.;:]{0,70}$")


@dataclass
class Regra:
    id: str
    titulo: str
    vicio: str                       # "formal" ou "material"
    gravidade: int
    padrao: str
    fundamentos: list
    explicacao: str
    sugestao: str
    excecao: str = ""                # se casar com a frase, não alerta
    nega: bool = True                # ignora quando a frase PROÍBE a conduta
    cond: Optional[Callable] = None  # recebe o contexto; devolve a gravidade ou 0
    precedente: str = ""


def _iniciativa(alta, duvida):
    """Só há vício se a iniciativa não for do Executivo."""
    return lambda c: {"parlamentar": alta, "executivo": 0}.get(c["iniciativa"], duvida)


def _subnacional(gravidade):
    """Só vale para projeto estadual ou municipal."""
    return lambda c: {"federal": 0, "indefinida": 1}.get(c["esfera"], gravidade)


def _municipal(gravidade):
    return lambda c: gravidade if c["esfera"] == "municipal" else 0


def _ordinaria(gravidade):
    """Matéria reservada a lei complementar tratada em lei ordinária."""
    return lambda c: gravidade if c["tipo"] in ("PL", "INDEFINIDO") else 0


REGRAS = [
    # ------------------------------------------------------------ INICIATIVA
    Regra("iniciativa-cargos", "Criação de cargo ou órgão por iniciativa parlamentar", "formal", 3,
          r"(ficam? criad[oa]s?|cria-se|criam-se|ficam? instituid[oa]s?|criacao de|ficam? extint[oa]s?)[^.;]{0,60}"
          r"\b(cargos?|funcoes gratificadas|empregos? publicos?|secretaria|ministerio|autarquia|departamento|"
          r"coordenadoria|diretoria|superintendencia|orgao)\b",
          ["art.61.§1.II", "art.2.caput", "art.84.VI"],
          "Leis que criam ou extinguem cargos e órgãos da administração são de iniciativa privativa do chefe do "
          "Executivo, regra que Estados e Municípios também seguem.",
          "Transformar a proposta em indicação ao Executivo ou retirar a criação do cargo ou órgão.",
          cond=_iniciativa(3, 2), precedente="STF, Tema 917 da repercussão geral"),
    Regra("iniciativa-servidores", "Regime ou remuneração de servidores", "formal", 3,
          r"((regime juridico|remuneracao|vencimentos?|gratificacao|adicional|reajuste|aposentadoria|estabilidade|"
          r"jornada|licenca)[^.;]{0,70}\b(servidor\w*|funcionari\w+ public\w+|professor\w* da rede|guardas municipais)"
          r"|\b(servidor\w*|funcionari\w+ public\w+)[^.;]{0,70}(terao direito|farao jus|fara jus|tera direito|gratificacao|"
          r"reajuste|vencimentos?))",
          ["art.61.§1.II", "art.37.X"],
          "Regime jurídico e remuneração de servidores dependem de projeto do chefe do Executivo (ou do próprio Poder, "
          "quando se trata de seus servidores).",
          "Retirar o dispositivo ou encaminhar indicação ao Executivo.",
          cond=_iniciativa(3, 2), precedente="STF, Tema 917 da repercussão geral"),
    Regra("iniciativa-atribuicoes", "Novas atribuições a órgão do Executivo", "formal", 2,
          r"\b(secretaria (municipal|estadual|de)|ministerio d[aeo]|prefeitura|poder executivo)\b[^.;]{0,60}"
          r"\b(devera|ficara (responsavel|encarregad)|sera responsavel|cabera|realizara|fiscalizara|promovera|"
          r"disponibilizara|implantara|fica obrigad)",
          ["art.61.§1.II", "art.84.VI", "art.2.caput"],
          "Projeto parlamentar pode instituir política pública e até gerar despesa, mas não pode redesenhar as "
          "atribuições dos órgãos do Executivo.",
          "Redigir como diretriz da política pública, sem nomear a secretaria nem detalhar suas tarefas.",
          excecao=r"regulament", cond=_iniciativa(2, 1), precedente="STF, Tema 917 da repercussão geral"),
    Regra("autorizativa", "Lei meramente autorizativa", "formal", 2,
          r"(fica[^.;]{0,15}" + EXEC + r"[^.;]{0,30}autorizad|autoriza[^.;]{0,5} " + EXEC + r")",
          ["art.61.§1.II", "art.2.caput"],
          "Projeto parlamentar que apenas autoriza o Executivo a fazer o que já é de sua competência exclusiva é "
          "tratado como inconstitucional na Câmara dos Deputados.",
          "Trocar o projeto por indicação legislativa ao Executivo.",
          excecao=r"credito (adicional|suplementar|especial)|operacao de credito|alienar|convenio internacional",
          cond=_iniciativa(2, 1), precedente="Súmula de Jurisprudência nº 1 da CCJC da Câmara dos Deputados"),
    Regra("prazo-regulamentar", "Prazo para o Executivo regulamentar a lei", "formal", 2,
          r"(" + EXEC + r"[^.;]{0,120}regulament[^.;]{0,90}(prazo|em ate|dentro de|no maximo)[^.;]{0,25}\d+|"
          r"(prazo|em ate|dentro de)[^.;]{0,30}\d+[^.;]{0,60}" + EXEC + r"[^.;]{0,60}regulament|"
          r"regulamentad[^.;]{0,30}" + EXEC + r"[^.;]{0,40}(prazo|em ate|dentro de)[^.;]{0,25}\d+)",
          ["art.2.caput", "art.84.IV"],
          "O STF entende que o Legislativo não pode fixar prazo para o chefe do Executivo regulamentar a lei, por "
          "ofensa à separação dos Poderes.",
          "Usar apenas \"O Poder Executivo regulamentará esta Lei\", sem prazo.",
          cond=_iniciativa(2, 1), precedente="STF, ADI 4728 e ADI 4727"),

    # ----------------------------------------------------------- COMPETÊNCIA
    Regra("competencia-penal", "Direito penal em lei estadual ou municipal", "formal", 3,
          r"(constitui(ra)? crime|e crime|pena( de|:| -| –)?\s*(reclusao|detencao|prisao)|tipifica\w* (o|como) crime)",
          ["art.22.I"], "Só a União pode criar crimes e penas.",
          "Substituir a sanção penal por sanção administrativa, dentro da competência local.",
          cond=_subnacional(3)),
    Regra("competencia-trabalho", "Direito do trabalho em lei estadual ou municipal", "formal", 2,
          r"\b(empregad[oa]s?|empregador\w*|contrato de trabalho|direitos trabalhistas|\bclt\b|piso salarial|"
          r"jornada de trabalho)\b",
          ["art.22.I", "art.7.caput"],
          "Regras sobre relação de emprego privada são de competência privativa da União. O piso salarial estadual só "
          "cabe por delegação de lei complementar federal.",
          "Limitar a norma aos servidores do próprio ente ou retirar o dispositivo.",
          excecao=r"servidor|emprego publico|pessoa juridica sem empregad", cond=_subnacional(2)),
    Regra("competencia-civil", "Direito civil, contratos ou planos de saúde em lei local", "formal", 2,
          r"(contratos? de (locacao|compra e venda|adesao)|usucapiao|planos? de saude|mensalidades? escolar\w*|"
          r"estacionamentos? (privad|particular|de shopping)|sucessao hereditaria|valor do aluguel)",
          ["art.22.I", "art.22.VII"],
          "Contratos, propriedade e seguros são matéria de direito civil, comercial e securitário, reservada à União.",
          "Limitar o texto a informação ao consumidor ou a posturas locais.", cond=_subnacional(2)),
    Regra("competencia-transito", "Trânsito e transporte em lei estadual ou municipal", "formal", 2,
          r"(codigo de transito|carteira (nacional )?de habilitacao|\bcnh\b|pontos na carteira|infrac(ao|oes) de transito|"
          r"uso d[eo] capacete|pelicula\w* (automotiv|nos vidros)|equipamentos? obrigatorios? (d|n)os veiculos)",
          ["art.22.XI"], "Legislar sobre trânsito e transporte é competência privativa da União.",
          "Tratar só de circulação, estacionamento e sinalização de vias locais.", cond=_subnacional(2)),
    Regra("transporte-aplicativo", "Proibição de transporte por aplicativo", "material", 3,
          r"(proibid|vedad|restring|limita)\w*[^.;]{0,80}(transporte[^.;]{0,50}aplicativo|aplicativos? de transporte|motorista\w* de aplicativo)",
          ["art.1.caput", "art.170.caput", "art.22.XI"],
          "O STF considera inconstitucional proibir ou restringir desproporcionalmente o transporte individual por "
          "aplicativo.", "Regulamentar e fiscalizar sem contrariar a lei federal nem inviabilizar a atividade.",
          nega=False, precedente="STF, Tema 967 da repercussão geral"),
    Regra("competencia-telecom", "Telecomunicações ou energia em lei local", "formal", 2,
          r"(telecomunicac\w+|operadoras? de (telefonia|celular|internet)|bloquead\w+ de (sinal|celular)|radiodifusao|"
          r"(concessionaria|distribuidora)s? de energia|antenas? de (telefonia|celular)|provedor(es)? de (internet|conexao))",
          ["art.22.IV", "art.21.XI", "art.21.XII"],
          "Telecomunicações, radiodifusão e energia são competência da União, que também explora ou delega os serviços.",
          "Restringir o projeto a uso do solo ou a direito à informação do consumidor.", cond=_subnacional(2)),
    Regra("competencia-educacao", "Diretrizes da educação em lei local", "formal", 2,
          r"(disciplina obrigatoria|linguagem neutra|ideologia de genero|ensino domiciliar|homeschooling|"
          r"(curriculo|grade curricular)[^.;]{0,50}(obrigatori|inclu)|(obrigatori|inclu)\w*[^.;]{0,50}(curriculo|grade curricular))",
          ["art.22.XXIV", "art.206.caput"],
          "Diretrizes e bases da educação são competência privativa da União; leis locais só podem suplementar.",
          "Tratar o conteúdo como tema transversal ou atividade complementar.", nega=False, cond=_subnacional(2)),
    Regra("competencia-sorteios", "Loterias, bingos ou apostas", "formal", 2,
          r"\b(bingos?|loterias?|jogo do bicho|cassinos?|apostas?)\b", ["art.22.XX"],
          "Legislar sobre consórcios e sorteios é privativo da União. Estados podem explorar loterias, mas não criar "
          "regras próprias sobre modalidades.", "Ater-se às modalidades previstas na legislação federal.",
          cond=_subnacional(2), precedente="STF, Súmula Vinculante 2"),
    Regra("competencia-publicidade", "Propaganda comercial em lei local", "formal", 2,
          r"(propaganda|publicidade)\s+(comercial|de (medicamento|bebida|produto|aliment|jogos|cigarro)\w*|infantil|dirigida)",
          ["art.22.XXIX"], "Só a União legisla sobre propaganda comercial.",
          "Limitar a regra à publicidade em bens públicos locais.", nega=False, cond=_subnacional(2)),
    Regra("competencia-licitacao", "Normas gerais de licitação em lei local", "formal", 2,
          r"(dispensa\w*|inexigibilidade|modalidade)[^.;]{0,30}licitac", ["art.22.XXVII", "art.37.XXI"],
          "Hipóteses de dispensa, inexigibilidade e modalidades são normas gerais, reservadas à União.",
          "Remeter à lei federal de licitações.", cond=_subnacional(2)),
    Regra("competencia-profissoes", "Regulamentação de profissão em lei local", "formal", 2,
          r"(regulament\w+|condicoes para|requisitos para)[^.;]{0,35}\bprofiss(ao|oes)\b", ["art.22.XVI", "art.5.XIII"],
          "Condições para o exercício de profissões são competência privativa da União.",
          "Retirar requisitos profissionais do texto.", cond=_subnacional(2)),
    Regra("competencia-armas", "Porte ou posse de arma em lei local", "formal", 3,
          r"(porte|posse) de armas?", ["art.21.VI", "art.22.XXI", "art.22.I"],
          "Material bélico e porte de arma são disciplinados pela União.", "Retirar o dispositivo.",
          cond=_subnacional(3)),
    Regra("policia-municipal", "Polícia municipal exige os requisitos da EC 142/2026", "formal", 1,
          r"policias? municipa(l|is)", ["art.144.§8-A", "art.144.§8"],
          "Desde a EC 142/2026 o Município pode criar polícia municipal, mas depende de carreira por concurso, "
          "acreditação, capacidade financeira própria e formação em padrões nacionais.",
          "Demonstrar no projeto o cumprimento de cada requisito.", cond=_municipal(1)),

    # ---------------------------------------------------- LEI COMPLEMENTAR
    Regra("reserva-lc", "Matéria reservada a lei complementar", "formal", 3,
          r"(imposto sobre grandes fortunas|emprestimo compulsorio|normas gerais (de|em materia de) (legislacao |direito )?tributari\w+|"
          r"(caso|hipotese)s? de inelegibilidade|sera\w* inelegive\w+|estatuto da magistratura|(institui|cria)\w*[^.;]{0,25}regiao metropolitana)",
          ["art.69.caput", "art.146.caput", "art.153.VII", "art.148.caput", "art.14.§9", "art.25.§3"],
          "A Constituição exige lei complementar para esta matéria, e o texto foi apresentado como lei ordinária.",
          "Reapresentar como Projeto de Lei Complementar.", cond=_ordinaria(3)),

    # ------------------------------------------------- TRIBUTÁRIO E FINANCEIRO
    Regra("taxa-iluminacao", "Taxa de iluminação pública", "material", 3,
          r"taxas?[^.;]{0,30}iluminacao publica", ["art.145.II", "art.149-A.caput"],
          "Iluminação pública não é serviço divisível e não pode ser custeada por taxa.",
          "Usar a contribuição prevista no art. 149-A.", precedente="STF, Súmula Vinculante 41"),
    Regra("imposto-novo", "Criação de imposto não previsto", "formal", 3,
          r"(fica\w* instituid|institui|cria)\w*[^.;]{0,20}\bimposto (sobre|de)\b", ["art.154.I", "art.150.I"],
          "Impostos fora da lista constitucional só podem ser criados pela União, por lei complementar.",
          "Verificar se o fato gerador cabe em tributo já previsto.",
          excecao=r"propriedade|transmissao|servicos|circulacao|veiculos|renda|produtos industrializados|importacao|exportacao|grandes fortunas",
          cond=lambda c: 3 if c["esfera"] != "federal" or c["tipo"] != "PLP" else 0),
    Regra("imunidade", "Imposto sobre templos, partidos, livros ou jornais", "material", 3,
          r"\b(impostos?|iptu|ipva|iss|itbi|icms)\b[^.;]{0,120}\b(templos?|igrejas?|entidades religiosas|partidos politicos|livros|jornais)\b",
          ["art.150.VI"], "Esses contribuintes e bens têm imunidade constitucional a impostos.",
          "Retirar a incidência.", excecao=r"imun|isent|isencao|nao incid"),
    Regra("vinculacao-receita", "Vinculação de receita de impostos", "material", 3,
          r"((\d+ ?%|por cento|percentual|parcela)[^.;]{0,60}(receita|arrecadacao)[^.;]{0,50}\b(impostos?|icms|iss|iptu|ipva|itbi)\b|"
          r"(receita|arrecadacao)[^.;]{0,30}\b(impostos?|icms|iss|iptu|ipva|itbi)\b[^.;]{0,60}(destinad|vinculad))",
          ["art.167.IV"], "A receita de impostos não pode ser vinculada a fundo, órgão ou despesa, salvo exceções "
          "constitucionais como saúde e ensino.", "Prever dotação orçamentária em vez de percentual da arrecadação.",
          excecao=r"saude|ensino|educacao"),
    Regra("salario-minimo", "Valor vinculado ao salário mínimo", "material", 2,
          r"(multas?|valor|indexad\w*|reajust\w+|vencimentos?|adicional|taxas?|base de calculo|gratificacao)[^.;]{0,80}salarios?[- ]minimos?",
          ["art.7.IV"], "É vedado usar o salário mínimo como indexador.",
          "Fixar o valor em reais, com correção por índice oficial.",
          excecao=r"renda|inferior|nao podera ser menor|beneficio previdenciario", precedente="STF, Súmula Vinculante 4"),
    Regra("beneficio-fiscal", "Benefício fiscal exige estimativa de impacto", "formal", 1,
          r"(\bisencao\b|ficam? isent\w+|\banistia\b|\bremissao\b|reducao d[ae] (aliquota|base de calculo)|credito presumido)",
          ["adct.113", "art.150.§6", "art.164-B.caput"],
          "Renúncia de receita deve vir com estimativa de impacto orçamentário e, desde a EC 143/2026, com compensação.",
          "Anexar a estimativa de impacto e indicar a compensação.",
          excecao=r"inscricao|concurso|\bpena\b|custas",
          cond=lambda c: 0 if re.search(r"estimativa d[eo] impacto|impacto orcamentario", c["tudo"]) else 1),

    # ------------------------------------------------- DIREITOS FUNDAMENTAIS
    Regra("penas-vedadas", "Pena proibida pela Constituição", "material", 3,
          r"(pena de morte|pena capital|(prisao|pena|reclusao) (de carater )?perpetu\w+|trabalhos? forcados?|pena de banimento|castigos? (corpora|fisico)\w*)",
          ["art.5.XLVII", "art.60.§4"], "A Constituição proíbe penas de morte (salvo guerra declarada), perpétuas, de "
          "trabalhos forçados, de banimento e cruéis. A proibição é cláusula pétrea.",
          "Retirar a sanção; nem emenda constitucional pode adotá-la.", excecao=r"guerra declarada"),
    Regra("tortura", "Admissão de tortura ou tratamento degradante", "material", 3,
          r"(autoriz|permit|admit)\w*[^.;]{0,60}(tortura|tratamento (desumano|degradante|cruel))",
          ["art.5.III", "art.5.XLIX"], "A vedação da tortura é absoluta.", "Retirar o dispositivo."),
    Regra("censura", "Censura ou licença prévia", "material", 3,
          r"(censura previa|(aprovacao|autorizacao|licenca|analise|submetid\w+)( previa)?[^.;]{0,60}(materias? jornalistica|publicacao de (noticia|jornal|livro)|conteudo jornalistic|obras? artistica)|"
          r"(imprensa|jornais|jornal|veiculos de comunicacao|materias? jornalistica\w*)[^.;]{0,90}(autorizacao|aprovacao|licenca|analise) previa)",
          ["art.5.IX", "art.220.caput", "art.220.§2", "art.220.§6"],
          "É vedada qualquer censura ou licença para a atividade jornalística, artística e de comunicação.",
          "Prever apenas responsabilização posterior, na forma da lei."),
    Regra("religiao-proibe", "Restrição a culto ou manifestação religiosa", "material", 3,
          r"(proibid|vedad|proibe)\w*[^.;]{0,50}(cultos?|manifestac\w+ religios|liturgia|simbolos religiosos|praticas religiosas)",
          ["art.5.VI", "art.19.I"], "A liberdade de crença e de culto é inviolável.",
          "Limitar-se a regras neutras de segurança, ruído ou uso do solo.",
          excecao=r"discrimin|intoleran|preconceit|perturb|impedir|vilipend", nega=False),
    Regra("religiao-impoe", "Imposição ou custeio de religião pelo poder público", "material", 3,
          r"((obrigatori|obrigad)\w*[^.;]{0,60}(oracao|leitura (d[ae] )?biblia|culto|ensino religioso)|"
          r"(subvenc|repass|destina|custe)\w*[^.;]{0,80}(igrejas?|templos?|cultos?|entidades? religiosas?))",
          ["art.19.I", "art.5.VI"], "O Estado é laico: não pode impor prática religiosa nem subvencionar cultos, "
          "ressalvada a colaboração de interesse público.", "Tornar a participação facultativa e retirar o custeio.",
          excecao=r"facultativ|assistencia social|interesse publico"),
    Regra("reuniao", "Autorização para manifestação ou reunião", "material", 3,
          r"((reuni(ao|oes)|manifestac(ao|oes)|passeatas?|protestos?)[^.;]{0,110}(depend\w+|mediante|exig\w+|somente|sem|condicionad\w+)[^.;]{0,40}(autorizacao|licenca|permissao))",
          ["art.5.XVI"], "O direito de reunião pacífica independe de autorização; exige-se apenas aviso prévio.",
          "Trocar autorização por aviso prévio à autoridade.",
          excecao=r"independ|reuni(ao|oes) d[aeo] (comissao|conselho|diretoria|mesa)"),
    Regra("judiciario", "Exclusão do controle judicial", "material", 3,
          r"((vedad|proibid|excluid|insuscetiv|nao cabera|nao cabe)\w*[^.;]{0,70}(judicia[lr]|judiciario)|"
          r"nao (poder\w+|ser\w+)[^.;]{0,50}(questionad|apreciad|revist|contestad|submetid)[^.;]{0,50}(judicia|justica))",
          ["art.5.XXXV"], "A lei não pode afastar do Judiciário lesão ou ameaça a direito.", "Retirar a restrição.",
          excecao=r"cessao|penhora|recuperacao judicial|constricao|(mandado|ordem|autorizacao|decisao) judicial", nega=False),
    Regra("ampla-defesa", "Sanção sem defesa ou contraditório", "material", 3,
          r"(\bsem\b|independentemente d[aeo]|dispensad\w+|vedad\w+)[^.;]{0,50}(direito (de|a) defesa|ampla defesa|contraditorio|previa defesa|defesa previa|processo administrativo)",
          ["art.5.LV", "art.5.LIV"], "Nenhuma sanção pode ser aplicada sem contraditório e ampla defesa.",
          "Prever notificação, prazo de defesa e recurso.", excecao=r"sem prejuizo", nega=False),
    Regra("inocencia", "Efeito penal antes do trânsito em julgado", "material", 2,
          r"(antes d[oe]|independentemente d[oe]|\bsem\b)( o)? transito em julgado", ["art.5.LVII"],
          "Ninguém pode ser considerado culpado antes do trânsito em julgado da condenação penal.",
          "Condicionar o efeito à condenação definitiva."),
    Regra("domicilio", "Entrada em domicílio sem ordem judicial", "material", 3,
          r"(ingress|entrar|entrada|adentr)\w*[^.;]{0,90}(domicilio|residencia|imove(l|is)|casas?)\b[^.;]{0,90}(\bsem\b|independentemente d)[^.;]{0,40}(mandado|ordem|autorizacao|consentimento)",
          ["art.5.XI"], "Fora de flagrante, desastre ou socorro, a entrada exige consentimento ou ordem judicial.",
          "Exigir mandado judicial.", excecao=r"abandonad|flagrante|socorro|desastre"),
    Regra("sigilo", "Quebra de sigilo sem ordem judicial", "material", 3,
          r"(quebra|acess|intercept|monitora|requisi)\w*[^.;]{0,100}(telefon|mensage|comunicac|bancari|dados|correspondenc)\w*[^.;]{0,90}(\bsem\b|independentemente d)[^.;]{0,30}(ordem|autorizacao|decisao|mandado|consentimento)",
          ["art.5.XII", "art.5.X", "art.5.LXXIX"], "Sigilo das comunicações, intimidade e dados pessoais são protegidos; a "
          "interceptação depende de ordem judicial.", "Condicionar o acesso a decisão judicial fundamentada."),
    Regra("retroatividade", "Efeito retroativo", "material", 2,
          r"(retroag\w+|efeitos? retroativ\w+|aplica\w*[^.;]{0,30}(fatos|atos|contratos)[^.;]{0,20}(anteriores|ocorridos antes|ja celebrados))",
          ["art.5.XXXVI", "art.5.XL", "art.150.III"],
          "A lei não pode prejudicar direito adquirido, ato jurídico perfeito e coisa julgada, nem retroagir para "
          "agravar pena ou cobrar tributo.", "Prever efeitos apenas para o futuro.",
          excecao=r"benefic|favorave|nao retroag|vedad"),
    Regra("residencia", "Preferência por origem ou residência", "material", 3,
          r"(concurso|cargos?|vagas?|licitac\w+|contratac\w+|matricula\w*)[^.;]{0,130}(exclusiv\w*|apenas|somente|preferencia\w*|reservad\w+|restrit\w+)[^.;]{0,70}(residentes?|domiciliad\w+|nascid\w+|naturais d|moradores)",
          ["art.19.III", "art.5.caput", "art.37.II"], "É vedado criar distinções entre brasileiros ou preferências por origem.",
          "Retirar o critério de residência ou naturalidade."),
    Regra("discriminacao", "Distinção por raça, religião, sexo ou deficiência", "material", 3,
          r"(vedad\w+|proibid\w+|exclusiv\w+ (para|a)|somente (para )?|apenas (para )?)[^.;]{0,45}\b(pessoas (brancas|negras)|homossexua\w+|heterossexua\w+|nordestin\w+|evangelic\w+|catolic\w+|cristaos|umbandistas|judeus|muculman\w+|(a|as|de|para) (mulheres|pessoas com deficiencia|gestantes))\b",
          ["art.5.caput", "art.3.caput", "art.5.I", "art.7.XXXI"],
          "Distinções por essas características são vedadas, salvo ação afirmativa justificada.",
          "Retirar a restrição ou demonstrar que é medida de inclusão.",
          excecao=r"discrimin|cobranca|recus|violencia|delegacia|vagao|abrigo|programa", nega=False),
    Regra("confisco", "Perda de bens sem indenização", "material", 3,
          r"((desapropri|expropri)\w*[^.;]{0,80}(sem|independentemente de)[^.;]{0,20}indenizac|\bconfisc(o|ad\w+|ar)\b)",
          ["art.5.XXII", "art.5.XXIV", "art.5.LIV", "art.243.caput"],
          "A desapropriação exige indenização prévia e justa, e a perda de bens depende do devido processo legal.",
          "Prever indenização e processo.", excecao=r"droga|entorpecente|trabalho escravo|organizac\w+ criminos"),
    Regra("associacao", "Filiação obrigatória", "material", 3,
          r"((obrigatori|compulsori)\w*[^.;]{0,40}(filiacao|associar-se|filiar-se)|(filiacao|associar-se|filiar-se)[^.;]{0,60}(obrigatori|compulsori))",
          ["art.5.XX", "art.8.V"], "Ninguém pode ser obrigado a associar-se ou filiar-se.", "Tornar a filiação voluntária.",
          excecao=r"partidaria|previdenci"),
    Regra("prisao-divida", "Prisão civil por dívida", "material", 3,
          r"(prisao civil|prisao[^.;]{0,30}(por divida|do devedor|por inadimpl))", ["art.5.LXVII"],
          "Só o devedor de alimentos pode sofrer prisão civil.", "Usar meios patrimoniais de cobrança.",
          excecao=r"aliment", precedente="STF, Súmula Vinculante 25"),
    Regra("extradicao", "Extradição de brasileiro nato", "material", 3,
          r"extradi\w+[^.;]{0,50}brasileir\w+", ["art.5.LI"], "O brasileiro nato nunca pode ser extraditado.",
          "Restringir às hipóteses de brasileiro naturalizado.", excecao=r"naturalizad"),
    Regra("prova-ilicita", "Uso de prova ilícita", "material", 3,
          r"((admit|aceit|utiliz|valid)\w*[^.;]{0,60}provas?[^.;]{0,40}ilicit|provas?[^.;]{0,40}ilicit\w*[^.;]{0,50}(admit|aceit|valid|utiliz))",
          ["art.5.LVI"], "Provas ilícitas são inadmissíveis.", "Retirar o dispositivo.", excecao=r"inadmissi"),
    Regra("tribunal-excecao", "Tribunal de exceção", "material", 3,
          r"(tribuna(l|is)|juizos?) de excecao", ["art.5.XXXVII"], "Não pode haver juízo ou tribunal de exceção.",
          "Retirar o dispositivo."),
    Regra("clausula-petrea", "Ofensa a cláusula pétrea", "material", 3,
          r"((abol|extin|suprim)\w*[^.;]{0,60}(forma federativa|voto (direto|secreto|universal)|separacao dos poderes|direitos e garantias individuais)|voto (censitario|indireto)|partido unico)",
          ["art.60.§4"], "O núcleo protegido pelo art. 60, § 4º, não pode ser abolido nem por emenda.",
          "Retirar o dispositivo."),
    # ------------------------------------------------------ SOCIAL E SERVIÇO PÚBLICO
    Regra("concurso", "Ingresso em cargo público sem concurso", "material", 3,
          r"((\bsem\b|independentemente d[aeo]|dispensad\w+)[^.;]{0,35}concurso|efetivad\w+[^.;]{0,70}(temporari|comissionad|contratad)|(temporari|comissionad|contratad)\w*[^.;]{0,60}\befetivad)",
          ["art.37.II", "art.37.IX"], "Cargo efetivo exige concurso público.", "Prever concurso.",
          excecao=r"excepcional interesse|em comissao|sem prejuizo", precedente="STF, Súmula Vinculante 43"),
    Regra("trabalho-infantil", "Trabalho proibido a menores", "material", 3,
          r"((autoriz|permit|permitid|admit)\w*[^.;]{0,80}(trabalho|labor)[^.;]{0,80}(menores de (idade|1[0-8]|dezoito|dezesseis)|a partir d[eo]s? (1[0-3]|dez|onze|doze|treze) anos|adolescentes?[^.;]{0,30}(noturno|perigos|insalubr))|trabalho (noturno|perigoso|insalubre)[^.;]{0,50}(menores|adolescentes)[^.;]{0,30}(permitid|autorizad))",
          ["art.7.XXXIII", "art.227.caput"], "Menores de 16 anos não podem trabalhar, salvo aprendizes a partir dos 14; e "
          "menores de 18 não podem ter trabalho noturno, perigoso ou insalubre.", "Ajustar às idades mínimas.",
          excecao=r"aprendiz"),
    Regra("direitos-trabalho", "Supressão de direito trabalhista", "material", 3,
          r"(extingu|suprim|elimin|\bsem direito|nao (tera|terao|fara|farao) (direito|jus))\w*[^.;]{0,60}(decimo terceiro|\bferias\b|licenca[- ]maternidade|\bfgts\b|aviso previo|repouso semanal|hora extra)",
          ["art.7.caput", "art.7.VIII", "art.7.XVII", "art.7.XVIII"],
          "O art. 7º garante esses direitos como patamar mínimo.", "Retirar a supressão.", nega=False),
]

NOMES_GRAVIDADE = {3: "alta", 2: "média", 1: "baixa"}


def _frase(texto, ini, fim):
    """Expande o trecho até os limites da frase."""
    corte = [m.end() for m in re.finditer(r"(?<!\bart)(?<!\bn)[.;]\s", texto[:ini], re.I)]
    a = corte[-1] if corte else 0
    m = re.search(r"[.;](\s|$)", texto[fim:])
    b = fim + m.end() if m else len(texto)
    return a, b


def _jornada(artigo, ntexto):
    """Compara os números de horas com o limite do art. 7º, XIII (EC 141/2026)."""
    for m in re.finditer(r"(jornada|duracao do trabalho|carga horaria de trabalho)[^.;]{0,100}?(\d{1,2})( \([a-z ]+\))? horas (semanais|por semana|diarias|por dia)", ntexto):
        horas, semanal = int(m[2]), m[4] in ("semanais", "por semana")
        if horas <= (40 if semanal else 8):
            continue
        grave = 3 if horas > (44 if semanal else 12) else 2
        regra = Regra("jornada", f"Jornada de {horas} horas {'semanais' if semanal else 'diárias'} acima do limite",
                      "material", grave, "", ["art.7.XIII", "art.7.XV"],
                      "A EC 141/2026 reduziu o limite para 40 horas semanais, com etapa de 42 horas a partir de 16/12/2026 "
                      "e 40 horas a partir de 16/12/2027. Jornada maior só com compensação por negociação coletiva.",
                      "Adequar ao limite de 8 horas diárias e 40 semanais.")
        yield regra, m.start(), m.end(), grave


def _alerta(regra, gravidade, artigo, trecho):
    return {"regra": regra.id, "titulo": regra.titulo, "vicio": regra.vicio, "gravidade": gravidade,
            "gravidade_nome": NOMES_GRAVIDADE[gravidade], "artigo": artigo, "trecho": trecho[:420],
            "fundamentos": regra.fundamentos, "explicacao": regra.explicacao, "sugestao": regra.sugestao,
            "precedente": regra.precedente}


def _regras_do_documento(ctx):
    """Vícios que só aparecem olhando o projeto inteiro."""
    ntotal = " ".join(normalizar(a["texto"]) for a in ctx["artigos"])
    tributo = None
    for a in ctx["artigos"]:
        n = normalizar(a["texto"])
        if re.search(r"(fica\w* (instituid|majorad|criad)|institui|majora|aumenta|eleva)\w*[^.;]{0,60}\b(imposto|taxa|tributo|contribuicao de|aliquota)\b", n):
            tributo = a
            break
    if tributo and re.search(r"em vigor na data d[ea] sua publicacao", ntotal) and \
            not re.search(r"noventa dias|90 \(|exercicio (financeiro )?seguinte|anterioridade", ntotal):
        yield _alerta(Regra("anterioridade", "Tributo com cobrança imediata", "material", 2, "",
                            ["art.150.III"], "Tributo criado ou aumentado, em regra, só pode ser cobrado no exercício "
                            "seguinte e após noventa dias. O projeto prevê vigência imediata sem essa ressalva.",
                            "Incluir cláusula de produção de efeitos com as duas anterioridades."),
                      2, tributo["numero"], tributo["texto"])
    if ctx["tipo"] != "PEC" and not re.search(r"estimativa d[eo] impacto|impacto orcamentario", ctx["tudo"]):
        for a in ctx["artigos"]:
            n = normalizar(a["texto"])
            if re.search(r"(fica\w* (instituid|criad|concedid)|institui|concede)\w*[^.;]{0,60}\b(auxilio|bolsa|subsidio|gratuidade|passe livre|beneficio (financeiro|mensal)|abono)", n):
                yield _alerta(Regra("impacto", "Nova despesa sem estimativa de impacto", "formal", 2, "",
                                    ["adct.113", "art.164-B.caput", "art.167.I"],
                                    "Proposição que cria despesa obrigatória precisa de estimativa de impacto orçamentário e "
                                    "financeiro; ela não foi localizada no PDF.",
                                    "Anexar a estimativa de impacto e a fonte de custeio."), 2, a["numero"], a["texto"])
                break


def avaliar(ctx: dict) -> list:
    """Aplica todas as regras. ctx: tipo, esfera, iniciativa, artigos, justificativa."""
    ctx = dict(ctx)
    ctx["tudo"] = normalizar(" ".join(a["texto"] for a in ctx["artigos"]) + " " + ctx.get("justificativa", ""))
    alertas = []
    for artigo in ctx["artigos"]:
        texto, ntexto = artigo["texto"], normalizar(artigo["texto"])
        for regra in REGRAS:
            gravidade = regra.cond(ctx) if regra.cond else regra.gravidade
            if not gravidade:
                continue
            for m in re.finditer(regra.padrao, ntexto):
                a, b = _frase(ntexto, m.start(), m.end())
                frase = ntexto[a:b]
                if regra.excecao and re.search(regra.excecao, frase):
                    continue
                if regra.nega and NEGACAO.search(ntexto[a:m.start()]):
                    continue
                alertas.append(_alerta(regra, gravidade, artigo["numero"], texto[a:b].strip()))
                break                                   # um alerta por regra e artigo
        for regra, i, f, gravidade in _jornada(artigo, ntexto):
            a, b = _frase(ntexto, i, f)
            alertas.append(_alerta(regra, gravidade, artigo["numero"], texto[a:b].strip()))
    alertas.extend(_regras_do_documento(ctx))
    return sorted(alertas, key=lambda x: (-x["gravidade"], x["artigo"]))


def veredito(alertas: list) -> dict:
    """Índice heurístico de 0 a 100: 1 - produto(1 - peso). NÃO é probabilidade."""
    peso = {3: 0.55, 2: 0.22, 1: 0.07}
    sobra = 1.0
    for a in alertas:
        sobra *= 1 - peso[a["gravidade"]]
    indice = round((1 - sobra) * 100)
    graves = sum(a["gravidade"] == 3 for a in alertas)
    medios = sum(a["gravidade"] == 2 for a in alertas)
    if graves:
        return {"codigo": "inconstitucional", "icone": "⛔", "titulo": "Provavelmente inconstitucional", "indice": indice,
                "resumo": f"Há {graves} indício(s) grave(s) de conflito com a Constituição."}
    if medios:
        return {"codigo": "ressalvas", "icone": "⚠️", "titulo": "Constitucionalidade duvidosa", "indice": indice,
                "resumo": f"Não há conflito grave, mas {medios} ponto(s) precisam de correção ou justificativa."}
    return {"codigo": "constitucional", "icone": "✅", "titulo": "Sem indícios de inconstitucionalidade", "indice": indice,
            "resumo": "Nenhum indício relevante foi localizado pelas regras do sistema."
                      + (" Há observações de menor peso." if alertas else "")}
