# video-highlight

로컬 영상에서 프레임 변화량이 큰 순간을 찾아 대표 프레임을 저장하고, 썸네일 그리드(`grid.jpg`)와 타임스탬프 노트(`notes.md`)를 만드는 Claude Code 플러그인입니다. Claude가 그리드를 보고 각 장면을 한 줄씩 설명합니다.

## 설치

```
claude plugin marketplace add <저장소 주소 또는 로컬 경로>
claude plugin install video-highlight@video-highlight
pip install -r requirements.txt
```

필요한 것: Python 3, `opencv-python`, `Pillow`. ffmpeg는 필요 없습니다.

## 사용

Claude Code에서 아래처럼 실행하거나 "이 영상 하이라이트 뽑아줘"라고 말하면 됩니다.

```
/video-highlight:video-highlight "C:\path\to\video.mp4"
```

스크립트만 직접 실행할 수도 있습니다.

```
python plugins/video-highlight/scripts/highlight.py video.mp4 --out output
```

| 옵션 | 기본값 | 설명 |
|---|---|---|
| `--threshold` | 8 | 이 값 이상 변하면 이벤트로 봅니다. 영상마다 조정이 필요합니다. |
| `--step` | 5 | N프레임마다 비교합니다. 크게 하면 빠르지만 짧은 변화를 놓칠 수 있습니다. |
| `--max-frames` | 12 | 저장할 최대 이벤트 수 (변화량이 큰 순서). |
| `--out` | output | 결과 저장 폴더. |

결과: `frame_XX_<초>s.jpg`(이벤트별 대표 프레임), `grid.jpg`, `notes.md`.

## 카카오톡 나와의 채팅 연동 (선택)

PlayMCP의 `KakaotalkChat-MemoChat` 도구가 연결돼 있으면, 분석이 끝난 뒤 Claude가 "나와의 채팅으로 요약을 보낼까요?"라고 묻습니다. 승인했을 때만 시각과 장면 요약을 텍스트로 보냅니다(이미지 전송은 지원하지 않습니다). 이벤트가 없으면 묻지 않습니다. 전송은 취소할 수 없으니 영상에 얼굴·번호판이 있으면 내용을 확인한 뒤 승인하세요.

## 동작 방식

1. `step` 프레임마다 흑백 + 블러 처리한 뒤 직전 샘플과의 평균 밝기 차이를 계산합니다.
2. 차이가 임계값 이상으로 이어지는 샘플을 이벤트 하나로 묶고, 변화량이 가장 큰 프레임을 대표로 저장합니다.
3. 대표 프레임으로 썸네일 그리드와 노트를 만듭니다.

## 한계

- "변했다"는 사실만 찾습니다. 득점, 사고 같은 의미는 구분하지 못합니다.
- 카메라 흔들림, 조명 변화, 장면 전환(컷)도 이벤트로 잡힙니다. 고정 카메라 영상에 가장 잘 맞습니다.
- 변화가 계속 이어지는 영상(예: 카메라가 움직이는 야외 영상)은 임계값 8에서 구간이 길게 합쳐질 수 있습니다. 이때는 `--threshold`를 올려 보세요.
- 로컬 영상 파일만 지원합니다. URL, RTSP 스트림은 지원하지 않습니다.
- 영상, 이미지, `output/` 폴더는 `.gitignore`로 제외했습니다.

## 확장 예정

- RTSP/HTTP 스트림 입력
- YOLO 기반 객체 등장 감지
- 이동 평균 기준의 이벤트 감지 (지속적인 움직임이 있는 영상 대응)
