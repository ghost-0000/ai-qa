"""학습자료 main.py / compare.py에서 '추가·변경한 줄만' 텍스트 치환으로 main_integrated.py, compare_ext.py를 만든다.
나머지 줄은 원문 그대로다(diff main.py main_integrated.py 로 확인). 실행: python make_variants.py"""
from pathlib import Path

HERE = Path(__file__).resolve().parent


def sub(text: str, old: str, new: str) -> str:
    assert old in text, f"치환 대상 없음: {old!r}"
    return text.replace(old, new)


m = (HERE / "main.py").read_text(encoding="utf-8")
m = sub(m, "from executor.test_executor import run_all\n",
        "from executor.test_executor import run_all\n"
        "from analyzers.result_store import connect, save_run      # [추가] SQLite 저장\n")
m = sub(m, "    records = run_all(config, args.type, args.limit)\n",
        "    try:\n"
        "        records = run_all(config, args.type, args.limit)\n"
        "    except Exception as e:      # [추가] 데이터 파일 없음·JSON 문법 오류 등 = 평가 자체 실패(종료 코드 2)\n"
        "        print(f\"평가 실행 실패: {type(e).__name__}: {e}\", file=sys.stderr)\n"
        "        return 2\n"
        "    if not records:             # [추가] 케이스 0건을 성공(0)으로 보지 않는다\n"
        "        print(\"평가할 케이스가 0건입니다\", file=sys.stderr)\n"
        "        return 2\n")
old = ('        out.write_text(json.dumps([r.to_dict() for r in records], ensure_ascii=False, indent=2),\n'
       '                       encoding="utf-8")\n')
m = sub(m, old, old +
        "        save_run(connect(), records)                                        # [추가] JSON과 동시에 DB 저장\n"
        "        Path(\"results/last_run_id.txt\").write_text(records[0].run_id)       # [추가] Jenkinsfile이 읽는 파일\n")
(HERE / "main_integrated.py").write_text(m, encoding="utf-8", newline="\n")

c = (HERE / "compare.py").read_text(encoding="utf-8")
c = sub(c, "from analyzers.result_analyzer import compare_runs\n",
        "from analyzers.result_analyzer_ext import compare_runs_ext as compare_runs      # [변경]\n")
c = sub(c, '        con.execute("UPDATE runs SET note=\'baseline\' WHERE run_id=?", (a.new,)); con.commit()\n',
        '        con.execute("UPDATE runs SET note=\'\' WHERE note=\'baseline\'")                    # [추가] 이전 기준 해제\n'
        '        con.execute("UPDATE runs SET note=\'baseline\' WHERE run_id=?", (a.new,)); con.commit()\n')
c = sub(c, '    return 3 if r["verdict"] == "REGRESSION" else 0\n',
        '    return {"REGRESSION": 3, "INCOMPLETE": 2}.get(r["verdict"], 0)      # [변경] 평가 오류는 2\n')
(HERE / "compare_ext.py").write_text(c, encoding="utf-8", newline="\n")
print("main_integrated.py, compare_ext.py 생성")
