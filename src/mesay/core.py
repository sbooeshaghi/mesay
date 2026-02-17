from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import wave

DEFAULT_MODEL = "mlx-community/Qwen3-TTS-12Hz-1.7B-Base-bf16"
DEFAULT_LANG_CODE = "English"
DEFAULT_PROFILE_NAME = "default"
SUPPORTED_LANGUAGES = [
    "Chinese",
    "English",
    "Japanese",
    "Korean",
    "German",
    "French",
    "Russian",
    "Portuguese",
    "Spanish",
    "Italian",
]

REFERENCE_TEXT_ENGLISH = (
    "Today I am recording a reference sample for scientific narration. "
    "In this project we analyze single cell transcriptomics data, estimate differential expression, "
    "and compare marker genes across tissues. The pipeline starts with quality control, normalization, "
    "and batch correction, then moves to principal component analysis and neighborhood graph construction. "
    "We evaluate clustering with silhouette score, adjusted rand index, and biological interpretability. "
    "For statistics, we report effect size, confidence interval, p value, and false discovery rate, "
    "and we confirm robustness with bootstrap resampling. In model training we monitor cross entropy loss, "
    "learning rate, and gradient stability during stochastic gradient descent. "
    "We also compare Bayesian and frequentist estimates to check posterior calibration. "
    "To validate generalization, we test held out datasets from independent laboratories "
    "and verify consistent ranking of canonical markers across platforms. "
    "Finally, we document every parameter, random seed, and software version "
    "so the results are reproducible, transparent, and ready for peer review."
)

REFERENCE_TEXT_BY_LANGUAGE = {
    "Chinese": (
        "我正在录制一段科学讲解的参考语音。"
        "在这个项目中，我们分析单细胞转录组数据，估计差异表达，并比较不同组织中的标记基因。"
        "流程从质量控制、归一化和批次校正开始，然后进行主成分分析和邻接图构建。"
        "我们用轮廓系数、调整兰德指数和生物学可解释性来评估聚类结果。"
        "在统计分析中，我们报告效应量、置信区间、p 值和假发现率，并通过自助法重采样检验稳健性。"
        "在模型训练中，我们跟踪交叉熵损失、学习率以及随机梯度下降过程中的梯度稳定性。"
        "我们还比较贝叶斯与频率学估计，以检查后验校准。"
        "为了验证泛化能力，我们在独立实验室的留出数据集上测试，并确认经典标记在不同平台上的排序一致。"
        "最后，我们记录所有参数、随机种子和软件版本，确保结果可复现、透明并可用于同行评审。"
    ),
    "English": REFERENCE_TEXT_ENGLISH,
    "Japanese": (
        "これは科学プレゼンテーション用の参照音声を録音するための文章です。"
        "この研究では、単一細胞トランスクリプトームデータを解析し、差次的発現を推定し、"
        "組織間でマーカー遺伝子を比較します。"
        "解析パイプラインは品質管理、正規化、バッチ補正から始まり、"
        "主成分分析と近傍グラフの構築へ進みます。"
        "クラスタリングはシルエットスコア、調整ランド指数、生物学的解釈可能性で評価します。"
        "統計では効果量、信頼区間、p 値、偽発見率を報告し、"
        "ブートストラップ再標本化で頑健性を確認します。"
        "モデル学習では交差エントロピー損失、学習率、確率的勾配降下法における勾配の安定性を監視します。"
        "さらにベイズ推定と頻度論的推定を比較して事後較正を確認します。"
        "最後に、すべてのパラメータ、乱数シード、ソフトウェア版本を記録し、"
        "結果の再現性と透明性を確保して査読に備えます。"
    ),
    "Korean": (
        "지금 과학 발표용 기준 음성을 녹음하고 있습니다. "
        "이 프로젝트에서는 단일세포 전사체 데이터를 분석하고, 차등 발현을 추정하며, "
        "조직 간 마커 유전자를 비교합니다. "
        "파이프라인은 품질 관리, 정규화, 배치 보정으로 시작한 뒤 "
        "주성분 분석과 이웃 그래프 구성을 수행합니다. "
        "군집 평가는 실루엣 점수, 조정 랜드 지수, 생물학적 해석 가능성으로 진행합니다. "
        "통계 단계에서는 효과 크기, 신뢰구간, p값, 거짓발견률을 보고하고 "
        "부트스트랩 재표본추출로 강건성을 확인합니다. "
        "모델 학습에서는 교차 엔트로피 손실, 학습률, 확률적 경사하강 과정의 그래디언트 안정성을 추적합니다. "
        "또한 베이지안 추정과 빈도주의 추정을 비교해 사후 보정을 점검합니다. "
        "마지막으로 모든 파라미터, 난수 시드, 소프트웨어 버전을 기록하여 "
        "결과의 재현성과 투명성을 확보하고 동료 심사에 대비합니다."
    ),
    "German": (
        "Ich nehme gerade eine Referenzaufnahme für wissenschaftliche Vorträge auf. "
        "In diesem Projekt analysieren wir Einzelzell-Transkriptomdaten, schätzen differenzielle Expression "
        "und vergleichen Markergene über verschiedene Gewebe hinweg. "
        "Die Pipeline beginnt mit Qualitätskontrolle, Normalisierung und Batch-Korrektur "
        "und geht dann zu Hauptkomponentenanalyse und Nachbarschaftsgraphen über. "
        "Das Clustering bewerten wir mit Silhouette-Score, Adjusted-Rand-Index und biologischer Interpretierbarkeit. "
        "Statistisch berichten wir Effektgröße, Konfidenzintervall, p-Wert und False-Discovery-Rate "
        "und prüfen die Robustheit mit Bootstrap-Resampling. "
        "Beim Training verfolgen wir Cross-Entropy-Loss, Lernrate und Gradientenstabilität "
        "während des stochastischen Gradientenabstiegs. "
        "Außerdem vergleichen wir bayesianische und frequentistische Schätzungen zur posterioren Kalibrierung. "
        "Zum Schluss dokumentieren wir alle Parameter, Zufalls-Seeds und Softwareversionen, "
        "damit die Ergebnisse reproduzierbar und transparent sind."
    ),
    "French": (
        "J'enregistre un échantillon de référence pour une narration scientifique. "
        "Dans ce projet, nous analysons des données de transcriptomique unicellulaire, "
        "estimons l'expression différentielle et comparons les gènes marqueurs entre tissus. "
        "Le pipeline commence par le contrôle qualité, la normalisation et la correction de lot, "
        "puis poursuit avec l'analyse en composantes principales et la construction d'un graphe de voisinage. "
        "Nous évaluons le clustering avec le score de silhouette, l'indice de Rand ajusté "
        "et l'interprétabilité biologique. "
        "Sur le plan statistique, nous rapportons la taille d'effet, l'intervalle de confiance, "
        "la valeur p et le taux de fausses découvertes, puis vérifions la robustesse par bootstrap. "
        "Pendant l'entraînement, nous suivons la perte d'entropie croisée, le taux d'apprentissage "
        "et la stabilité des gradients sous descente de gradient stochastique. "
        "Enfin, nous documentons tous les paramètres, seeds aléatoires et versions logicielles."
    ),
    "Russian": (
        "Сейчас я записываю эталонный голосовой фрагмент для научного доклада. "
        "В этом проекте мы анализируем данные одно-клеточной транскриптомики, оцениваем дифференциальную экспрессию "
        "и сравниваем маркерные гены между тканями. "
        "Конвейер начинается с контроля качества, нормализации и коррекции батч-эффектов, "
        "после чего выполняются анализ главных компонент и построение графа соседства. "
        "Кластеризацию мы оцениваем по silhouette score, adjusted Rand index и биологической интерпретируемости. "
        "В статистической части мы сообщаем размер эффекта, доверительный интервал, p-значение "
        "и долю ложных открытий, а устойчивость проверяем бутстрэп-ресемплированием. "
        "При обучении модели мы отслеживаем кросс-энтропийную функцию потерь, шаг обучения "
        "и стабильность градиентов при стохастическом градиентном спуске. "
        "Также сравниваем байесовские и частотные оценки для проверки калибровки апостериорных вероятностей."
    ),
    "Portuguese": (
        "Estou gravando uma amostra de referência para narração científica. "
        "Neste projeto, analisamos dados de transcriptômica de célula única, estimamos expressão diferencial "
        "e comparamos genes marcadores entre tecidos. "
        "O pipeline começa com controle de qualidade, normalização e correção de batch, "
        "depois segue para análise de componentes principais e construção de grafo de vizinhança. "
        "Avaliamos o agrupamento com silhouette score, adjusted Rand index e interpretabilidade biológica. "
        "Na estatística, reportamos tamanho de efeito, intervalo de confiança, valor de p "
        "e taxa de falsa descoberta, além de confirmar robustez com bootstrap. "
        "No treinamento do modelo, monitoramos perda de entropia cruzada, taxa de aprendizado "
        "e estabilidade dos gradientes durante descida de gradiente estocástica. "
        "Também comparamos estimativas bayesianas e frequentistas para checar calibração posterior. "
        "Por fim, documentamos parâmetros, sementes aleatórias e versões de software."
    ),
    "Spanish": (
        "Estoy grabando una muestra de referencia para narración científica. "
        "En este proyecto analizamos datos de transcriptómica de célula única, estimamos expresión diferencial "
        "y comparamos genes marcadores entre tejidos. "
        "El flujo comienza con control de calidad, normalización y corrección por lotes, "
        "y después continúa con análisis de componentes principales y construcción de un grafo de vecindad. "
        "Evaluamos el agrupamiento con silhouette score, índice de Rand ajustado "
        "e interpretabilidad biológica. "
        "En estadística reportamos tamaño del efecto, intervalo de confianza, valor p "
        "y tasa de falsos descubrimientos, y verificamos robustez con remuestreo bootstrap. "
        "Durante el entrenamiento seguimos la pérdida de entropía cruzada, la tasa de aprendizaje "
        "y la estabilidad de gradientes en descenso estocástico. "
        "También comparamos estimaciones bayesianas y frecuentistas para revisar la calibración posterior."
    ),
    "Italian": (
        "Sto registrando un campione di riferimento per narrazione scientifica. "
        "In questo progetto analizziamo dati di trascrittomica a singola cellula, stimiamo l'espressione differenziale "
        "e confrontiamo i geni marker tra tessuti. "
        "La pipeline parte da controllo di qualità, normalizzazione e correzione dei batch, "
        "poi passa all'analisi delle componenti principali e alla costruzione del grafo di vicinato. "
        "Valutiamo il clustering con silhouette score, indice di Rand corretto "
        "e interpretabilità biologica. "
        "Dal punto di vista statistico riportiamo dimensione dell'effetto, intervallo di confidenza, p-value "
        "e false discovery rate, verificando la robustezza con bootstrap. "
        "Nel training monitoriamo perdita di entropia incrociata, learning rate "
        "e stabilità dei gradienti durante la discesa del gradiente stocastica. "
        "Infine confrontiamo stime bayesiane e frequentiste e documentiamo parametri, seed e versioni software."
    ),
}
DEFAULT_REFERENCE_TEXT = REFERENCE_TEXT_BY_LANGUAGE["English"]
_LANGUAGE_LOOKUP = {lang.lower(): lang for lang in SUPPORTED_LANGUAGES}


class MesayError(RuntimeError):
    pass


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def mesay_home() -> Path:
    raw = os.environ.get("MESAY_HOME", "~/.mesay")
    return Path(raw).expanduser().resolve()


def normalize_language(language: str | None, default: str = DEFAULT_LANG_CODE) -> str:
    if language is None or not str(language).strip():
        return default
    key = str(language).strip().lower()
    canonical = _LANGUAGE_LOOKUP.get(key)
    if canonical is None:
        raise MesayError(
            f"Unsupported language '{language}'. Supported languages: {', '.join(SUPPORTED_LANGUAGES)}"
        )
    return canonical


def profiles_root() -> Path:
    return mesay_home() / "profiles"


def profile_dir(profile: str) -> Path:
    return profiles_root() / profile


def profile_json_path(profile: str) -> Path:
    return profile_dir(profile) / "profile.json"


def _ensure_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


def _read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, obj: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def load_profile(profile: str) -> dict[str, Any]:
    p = profile_json_path(profile)
    if not p.exists():
        raise MesayError(
            f"No voice profile named '{profile}' was found. "
            f"First run: mesay train -p {profile}"
        )
    return _read_json(p)


def _save_profile(profile: str, data: dict[str, Any]) -> dict[str, Any]:
    data["name"] = profile
    data.setdefault("created_at", _now_iso())
    data["updated_at"] = _now_iso()
    data.setdefault("model", DEFAULT_MODEL)
    data["lang_code"] = normalize_language(str(data.get("lang_code", DEFAULT_LANG_CODE)))
    _write_json(profile_json_path(profile), data)
    return data


def _estimate_model_size_bytes(model: str) -> int | None:
    from huggingface_hub import HfApi

    try:
        info = HfApi().model_info(model, files_metadata=True)
    except Exception:
        return None
    total = 0
    found = False
    for sibling in info.siblings or []:
        size = getattr(sibling, "size", None)
        if size is None:
            continue
        found = True
        total += int(size)
    return total if found else None


def _disk_free_bytes(path: Path) -> int:
    usage = shutil.disk_usage(path)
    return int(usage.free)


def install_models(model: str = DEFAULT_MODEL, min_free_gb: float = 10.0) -> dict[str, Any]:
    from huggingface_hub import snapshot_download

    if shutil.which("uvx") is None:
        raise MesayError("`uvx` is required but was not found on PATH.")

    home = mesay_home()
    _ensure_dir(home)
    free = _disk_free_bytes(home)
    est = _estimate_model_size_bytes(model)

    min_free_bytes = int(min_free_gb * (1024**3))
    if free < min_free_bytes:
        raise MesayError(
            f"Insufficient free space: {free / (1024**3):.2f} GB available, "
            f"need at least {min_free_gb:.2f} GB."
        )
    if est is not None:
        needed = int(est * 1.25)
        if free < needed:
            raise MesayError(
                f"Estimated model size is {est / (1024**3):.2f} GB; "
                f"available free space is {free / (1024**3):.2f} GB."
            )

    local_path = snapshot_download(repo_id=model)
    return {
        "model": model,
        "local_path": local_path,
        "estimated_size_bytes": est,
        "free_space_bytes": free,
    }


def _reference_text_paths(profile_root: Path) -> dict[str, str]:
    text_root = profile_root / "ref_texts"
    paths: dict[str, str] = {}
    for language in SUPPORTED_LANGUAGES:
        dst = text_root / f"{language.lower()}.txt"
        paths[language] = str(dst)
    return paths


def _write_reference_texts(profile_root: Path) -> dict[str, str]:
    paths = _reference_text_paths(profile_root)
    for language, out_path in paths.items():
        p = Path(out_path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(REFERENCE_TEXT_BY_LANGUAGE[language] + "\n", encoding="utf-8")
    return paths


def train_profile(
    profile: str,
    ref_audio: str | None = None,
    write_ref_text: bool = True,
    language: str | None = None,
) -> dict[str, Any]:
    pdir = profile_dir(profile)
    _ensure_dir(pdir)
    selected_language = normalize_language(language, default=DEFAULT_LANG_CODE)

    data: dict[str, Any]
    pj = profile_json_path(profile)
    if pj.exists():
        data = _read_json(pj)
    else:
        data = {}

    existing_paths = data.get("ref_text_paths")
    has_all_paths = isinstance(existing_paths, dict) and all(
        isinstance(existing_paths.get(lang), str) and Path(existing_paths[lang]).exists()
        for lang in SUPPORTED_LANGUAGES
    )
    if write_ref_text or not has_all_paths:
        data["ref_text_paths"] = _write_reference_texts(pdir)
    else:
        data["ref_text_paths"] = {lang: str(existing_paths[lang]) for lang in SUPPORTED_LANGUAGES}

    data["lang_code"] = selected_language
    data["ref_text_path"] = data["ref_text_paths"][selected_language]

    if ref_audio:
        src = Path(ref_audio).expanduser().resolve()
        if not src.exists():
            raise MesayError(f"Reference audio file not found: {src}")
        ext = src.suffix.lower() if src.suffix else ".m4a"
        dst = pdir / f"ref_audio{ext}"
        shutil.copy2(src, dst)
        data["ref_audio_path"] = str(dst)

    _save_profile(profile, data)
    return data


def _chunk_text(text: str, max_chars: int) -> list[str]:
    compact = " ".join(text.split())
    if not compact:
        return []
    if len(compact) <= max_chars:
        return [compact]

    sentences = re.split(r"(?<=[.!?])\s+", compact)
    chunks: list[str] = []
    current = ""
    for sentence in sentences:
        sentence = sentence.strip()
        if not sentence:
            continue
        candidate = sentence if not current else f"{current} {sentence}"
        if len(candidate) <= max_chars:
            current = candidate
            continue
        if current:
            chunks.append(current)
            current = ""
        if len(sentence) <= max_chars:
            current = sentence
            continue
        words = sentence.split()
        line = ""
        for w in words:
            c = w if not line else f"{line} {w}"
            if len(c) <= max_chars:
                line = c
            else:
                if line:
                    chunks.append(line)
                line = w
        if line:
            current = line
    if current:
        chunks.append(current)
    return chunks


def _run(cmd: list[str], cwd: str | None = None) -> None:
    subprocess.run(cmd, cwd=cwd, check=True)


def _concat_wav(inputs: list[Path], output: Path) -> None:
    if not inputs:
        raise MesayError("No audio chunks to concatenate.")
    with wave.open(str(output), "wb") as out:
        params = None
        for wav_path in inputs:
            with wave.open(str(wav_path), "rb") as inp:
                if params is None:
                    params = inp.getparams()
                    out.setparams(params)
                else:
                    p = inp.getparams()
                    if (
                        p.nchannels != params.nchannels
                        or p.sampwidth != params.sampwidth
                        or p.framerate != params.framerate
                    ):
                        raise MesayError("Chunk audio format mismatch; cannot safely concatenate.")
                out.writeframes(inp.readframes(inp.getnframes()))


def _transcode_with_ffmpeg(src: Path, dst: Path) -> None:
    if shutil.which("ffmpeg") is None:
        raise MesayError("ffmpeg is required for non-wav output.")
    _run(["ffmpeg", "-y", "-i", str(src), str(dst)])


def _profile_ref_text(profile_data: dict[str, Any]) -> str:
    profile_name = str(profile_data.get("name", DEFAULT_PROFILE_NAME))
    ref_text_path = profile_data.get("ref_text_path", "")
    if not ref_text_path:
        raise MesayError(
            f"Profile '{profile_name}' is not fully initialized (missing reference text). "
            f"Run: mesay train -p {profile_name}"
        )
    p = Path(ref_text_path)
    if not p.exists():
        raise MesayError(
            f"Reference text file is missing for profile '{profile_name}' ({p}). "
            f"Run: mesay train -p {profile_name}"
        )
    text = p.read_text(encoding="utf-8").strip()
    if not text:
        raise MesayError(
            f"Reference text file is empty for profile '{profile_name}' ({p}). "
            f"Run: mesay train -p {profile_name}"
        )
    return text


def _profile_ref_audio(profile_data: dict[str, Any]) -> Path:
    profile_name = str(profile_data.get("name", DEFAULT_PROFILE_NAME))
    ref_audio_path = profile_data.get("ref_audio_path", "")
    if not ref_audio_path:
        raise MesayError(
            f"Profile '{profile_name}' is missing reference audio. "
            f"Run: mesay train -p {profile_name} -r /path/to/ref_audio.m4a"
        )
    p = Path(ref_audio_path)
    if not p.exists():
        raise MesayError(
            f"Reference audio file is missing for profile '{profile_name}' ({p}). "
            f"Run: mesay train -p {profile_name} -r /path/to/ref_audio.m4a"
        )
    return p


def synthesize_text(
    text: str,
    profile: str = DEFAULT_PROFILE_NAME,
    output_path: Path | str = Path("mesay_output.wav"),
    model: str | None = None,
    lang_code: str | None = None,
    chunk_max_chars: int = 420,
) -> Path:
    if shutil.which("uvx") is None:
        raise MesayError("`uvx` is required but was not found on PATH.")

    profile_data = load_profile(profile)
    ref_audio = _profile_ref_audio(profile_data)
    ref_text = _profile_ref_text(profile_data)
    chosen_model = model or str(profile_data.get("model", DEFAULT_MODEL))
    chosen_lang = normalize_language(lang_code or str(profile_data.get("lang_code", DEFAULT_LANG_CODE)))

    chunks = _chunk_text(text, max_chars=chunk_max_chars)
    if not chunks:
        raise MesayError("Input text is empty after normalization.")

    out_path = Path(output_path).expanduser().resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    chunk_wavs: list[Path] = []
    with tempfile.TemporaryDirectory(prefix="mesay_") as td:
        root = Path(td)
        for i, chunk in enumerate(chunks, start=1):
            cdir = root / f"chunk_{i:03d}"
            cdir.mkdir(parents=True, exist_ok=True)
            cmd = [
                "uvx",
                "--from",
                "mlx-audio",
                "--prerelease=allow",
                "mlx_audio.tts.generate",
                "--model",
                chosen_model,
                "--lang_code",
                chosen_lang,
                "--ref_audio",
                str(ref_audio),
                "--ref_text",
                ref_text,
                "--text",
                chunk,
                "--output_path",
                str(cdir),
                "--file_prefix",
                "audio",
            ]
            _run(cmd)
            candidates = sorted(cdir.glob("*.wav"))
            if not candidates:
                raise MesayError(f"No generated wav for chunk {i}.")
            chunk_wavs.append(candidates[0])

        merged_wav = root / "merged.wav"
        if len(chunk_wavs) == 1:
            shutil.copy2(chunk_wavs[0], merged_wav)
        else:
            _concat_wav(chunk_wavs, merged_wav)

        if out_path.suffix.lower() in {"", ".wav"}:
            if out_path.suffix == "":
                out_path = out_path.with_suffix(".wav")
            shutil.copy2(merged_wav, out_path)
        else:
            _transcode_with_ffmpeg(merged_wav, out_path)

    return out_path
