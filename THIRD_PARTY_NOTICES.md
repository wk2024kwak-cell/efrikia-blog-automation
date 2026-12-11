# 제3자 코드 고지 (Third-party notices)

이 저장소에는 다른 프로젝트의 코드를 옮겨 오거나(일부는 수정) 그 도구로 생성한 파일이 있습니다. 각 파일의 원 저작권과 라이선스는 아래와 같습니다.

## Hugo

- 대상 파일: `site/themes/efrikia/layouts/_markup/render-link.html`
- 원본: Hugo v0.172.0 `tpl/tplimpl/embedded/templates/_markup/render-link.html`
  (https://github.com/gohugoio/hugo/blob/v0.172.0/tpl/tplimpl/embedded/templates/_markup/render-link.html)
- 저작권: Copyright The Hugo Authors
- 라이선스: Apache License 2.0. 전문은 [`LICENSES/Apache-2.0-Hugo.txt`](LICENSES/Apache-2.0-Hugo.txt)에 있습니다(Hugo 저장소의 `LICENSE`를 그대로 옮긴 것).
- 수정 사항: 머리말 주석을 추가했습니다. 그리고 페이지·리소스를 찾지 못한 경로를 그대로 두는 대신 `_partials/site-url.html`로 넘겨, baseURL의 하위 경로를 붙이도록 바꿨습니다.

Hugo 저장소에는 NOTICE 파일이 없습니다(v0.172.0 기준).

## Chroma

- 대상 파일: `site/themes/efrikia/assets/css/syntax.css`
- 원본: Chroma v2.27.0의 `github-dark` 스타일(`styles/github-dark.xml`)
  (https://github.com/alecthomas/chroma/blob/v2.27.0/styles/github-dark.xml).
  Hugo v0.172.0에 포함된 Chroma로 `hugo gen chromastyles --style=github-dark`를 실행해 만든 CSS이며, 수정하지 않았습니다.
- 저작권: Copyright (C) 2017 Alec Thomas
- 라이선스: MIT License. 전문은 [`LICENSES/MIT-Chroma.txt`](LICENSES/MIT-Chroma.txt)에 있습니다(Chroma 저장소의 `COPYING`을 그대로 옮긴 것). 이 파일 뒷부분의 SIL Open Font License는 Chroma의 SVG 포매터용 글꼴에 대한 것으로, 이 저장소는 그 글꼴을 쓰지 않습니다.

Chroma 저장소에는 NOTICE 파일이 없습니다(v2.27.0 기준).

## 버전을 올릴 때

Hugo를 올리면서 위 파일을 다시 맞추거나(`render-link.html`) 다시 생성하면(`syntax.css`), 이 문서와 `render-link.html` 머리말에 적힌 버전과 링크도 함께 바꿉니다. Hugo 버전은 `site/tools-versions.env`, 그 Hugo에 포함된 Chroma 버전은 Hugo 저장소의 `go.mod`에서 확인합니다.
