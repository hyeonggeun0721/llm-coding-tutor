# src: 튜터 전체 연결

- `tutor.py`: 컴파일·실행(clang) → 진단(분류기·검색 / 출력 비교·실패한 테스트) → 1·2단계 템플릿, 3단계 LLM → 검사기
- `demo_cases.py`: 시연·점검용 학생 제출 6개 (컴파일 오류 3, 논리 오류 3)
- 함께 쓰는 파일: `experiments/tegcer/other_templates.py`(1·2단계 컴파일 오류 템플릿), `src/hint_checker.py`(검사기 v4, 이완석. 이전 `experiments/hint_quality/checker_v3.py`를 대체)
- Colab 실행: `demo/tutor_demo.ipynb` (위 파일들을 `%%writefile`로 넣어 두었으므로 저장소 없이 돈다)

로컬에서 모델 없이 흐름만 확인:
```
cd src && PYTHONPATH=../experiments/tegcer python3 -c "from tutor import Tutor; from demo_cases import DEMO; t=Tutor(load_models=False); s=t.start(**{k:DEMO[0][k] for k in ('code','task','tests')}); print(s.summary(), s.hint(2))"
```
