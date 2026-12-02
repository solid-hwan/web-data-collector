# Third-party notices

웹 데이터 수집기의 구현·문서·예제는 사용자 요구사항을 기준으로 새로 작성했습니다. 기존 외부 크롤러 소스·문구·프로필·시험을 옮기지 않았습니다. 런타임 라이브러리는 pip로 별도 설치하며, 아래 배포 패키지에 실린 원문 고지를 그대로 동봉합니다. 각 라이브러리 저작권은 원 저작자에게 있습니다.

| Package | Version | License files |
|---|---|---|
| beautifulsoup4 | 4.15.0 | [beautifulsoup4-AUTHORS](docs/licenses/beautifulsoup4-AUTHORS), [beautifulsoup4-LICENSE](docs/licenses/beautifulsoup4-LICENSE) |
| soupsieve | 4.1.4 | [soupsieve-LICENSE.md](docs/licenses/soupsieve-LICENSE.md) |
| typing_extensions | 4.16.0 | [typing_extensions-LICENSE](docs/licenses/typing_extensions-LICENSE) |
| openpyxl | 3.1.5 | [openpyxl-LICENCE.rst](docs/licenses/openpyxl-LICENCE.rst) |
| et_xmlfile | 2.0.0 | [et_xmlfile-AUTHORS.txt](docs/licenses/et_xmlfile-AUTHORS.txt), [et_xmlfile-LICENCE.python](docs/licenses/et_xmlfile-LICENCE.python), [et_xmlfile-LICENCE.rst](docs/licenses/et_xmlfile-LICENCE.rst) |
| playwright | 1.61.0 | [playwright-LICENSE](docs/licenses/playwright-LICENSE) |
| pyee | 13.0.1 | [pyee-LICENSE](docs/licenses/pyee-LICENSE) |
| greenlet | 3.5.4 | [greenlet-LICENSE](docs/licenses/greenlet-LICENSE), [greenlet-LICENSE.PSF](docs/licenses/greenlet-LICENSE.PSF) |
| setuptools | 84.2.1 | [라이선스](docs/licenses/setuptools-84.2.1.dist-info/licenses/LICENSE), [동봉된 구성요소 고지](docs/licenses/setuptools/) |
| wheel | 0.48.0 | [라이선스](docs/licenses/wheel-0.48.0.dist-info/licenses/LICENSE.txt) |
| packaging | 26.4 | [라이선스](docs/licenses/packaging-26.4.dist-info/licenses/LICENSE), [Apache](docs/licenses/packaging-26.4.dist-info/licenses/LICENSE.APACHE), [BSD](docs/licenses/packaging-26.4.dist-info/licenses/LICENSE.BSD) |

기본 설치는 빌드 도구인 setuptools·wheel과 wheel이 사용하는 packaging을 프로젝트 가상환경에 설치합니다. Playwright·pyee·greenlet는 선택 브라우저 의존성입니다. 위 파일은 해당 버전의 PyPI wheel에 실린 저작권·허가 고지의 사본입니다. 배포 ZIP에는 브라우저 바이너리와 라이브러리 실행 파일을 포함하지 않습니다.

Optional Playwright bundled runtime notices: [playwright-playwright_driver_LICENSE](docs/licenses/playwright-playwright_driver_LICENSE), [playwright-playwright_driver_package_LICENSE](docs/licenses/playwright-playwright_driver_package_LICENSE), [playwright-playwright_driver_package_NOTICE](docs/licenses/playwright-playwright_driver_package_NOTICE), [playwright-playwright_driver_package_ThirdPartyNotices.txt](docs/licenses/playwright-playwright_driver_package_ThirdPartyNotices.txt), [playwright-playwright_driver_package_lib_serverRegistry.js.LICENSE](docs/licenses/playwright-playwright_driver_package_lib_serverRegistry.js.LICENSE), [playwright-playwright_driver_package_lib_utilsBundle.js.LICENSE](docs/licenses/playwright-playwright_driver_package_lib_utilsBundle.js.LICENSE).
