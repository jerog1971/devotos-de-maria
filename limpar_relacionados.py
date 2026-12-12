import argparse
import re
from pathlib import Path

# Captura desde 'Artigo relacionado:' ou 'Artigos relacionados:' (com possível fechamento de tag/espaço)
# até imediatamente antes de 'Fonte:' / 'fonte:' (mesmo que venha após </div> ou início de linha).
BLOCK_RE = re.compile(
    r"(?:(?:</div>|<br\s*/?>|\s)*)"
    r"artigos?\s+relacionados?\s*:?\s*(?:</div>|<br\s*/?>|\s)*"
    r".*?"
    r"(?=(?:</div>|<br\s*/?>|\s)*(?:<[^>]+>\s*)*(?:fonte\s*:))",
    re.IGNORECASE | re.DOTALL,
)


def process_markdown(text: str):
    has_start = re.search(r"artigos?\s+relacionados?\s*:?", text, re.IGNORECASE) is not None
    if not has_start:
        return text, None

    has_source_after = False
    if has_start:
        start_pos = re.search(r"artigos?\s+relacionados?\s*:?", text, re.IGNORECASE).start()
        has_source_after = re.search(r"fonte\s*:", text[start_pos:], re.IGNORECASE) is not None

    if not has_source_after:
        return text, "SEM_FONTE_APOS_BLOCO"

    removed_matches = []

    def repl(match):
        removed_matches.append(match.group(0).strip())
        # Deixa uma quebra de linha limpa antes da linha da Fonte
        return "\n\n"

    new_text, count = BLOCK_RE.subn(repl, text, count=1)

    if count == 0 or new_text == text:
        return text, "NAO_CASOU_PADRAO_REVISAR"

    # Evita excesso de quebras de linha antes de Fonte:
    new_text = re.sub(r"\n{3,}(?=(?:<[^>]+>\s*)*fonte\s*:)", "\n\n", new_text, flags=re.IGNORECASE)
    return new_text, removed_matches[0] if removed_matches else ""


def main():
    parser = argparse.ArgumentParser(
        description="Remove blocos de Artigo(s) relacionado(s) até Fonte: mantendo a fonte."
    )
    parser.add_argument("content_dir", nargs="?", default="content", help="Pasta base dos arquivos .md (padrão: content)")
    parser.add_argument("--apply", action="store_true", help="Grava as alterações nos arquivos (sem isso, roda em dry-run)")
    args = parser.parse_args()

    base = Path(args.content_dir)
    md_files = sorted(base.rglob("*.md"))

    changed_count = 0
    flagged = []

    for path in md_files:
        original = path.read_text(encoding="utf-8")
        updated, info = process_markdown(original)

        if info in ("SEM_FONTE_APOS_BLOCO", "NAO_CASOU_PADRAO_REVISAR"):
            flagged.append((str(path), info))
        elif info is not None:
            changed_count += 1
            print(f"[{'APLICADO' if args.apply else 'DRY-RUN'}] {path}")
            print(f"  Removido: {info[:220]}{'...' if len(info) > 220 else ''}")
            if args.apply:
                path.write_text(updated, encoding="utf-8")

    print("\n--- Resumo ---")
    print(f"Arquivos .md analisados: {len(md_files)}")
    print(f"Arquivos com bloco removido: {changed_count}")
    print(f"Arquivos para revisão manual: {len(flagged)}")
    for f, motivo in flagged:
        print(f"  [REVISAR - {motivo}] {f}")


if __name__ == "__main__":
    main()
