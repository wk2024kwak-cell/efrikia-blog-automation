---
title: "미 전쟁부 첫 SI·ML 전용 HPC 시스템 'Patriot', 데이터 계층은 Hammerspace가 맡았습니다"
tags: ["Hammerspace", "HPC", "AI 인프라", "pNFS", "NVIDIA", "고객 사례"]
source_url: https://hammerspace.com/hammerspace-powers-first-super-intelligence-factory-for-department-of-war/
source_date: 2026-12-01
---

안녕하세요! 이프리키아테크놀로지입니다.

Hammerspace가 12월 1일 NVIDIA GTC DC에서 흥미로운 구축 사례를 발표했습니다. 미국 전쟁부(Department of War, 이하 DoW)가 슈퍼 인텔리전스(Super Intelligence, 이하 SI)와 머신러닝(Machine Learning, 이하 ML)만을 위해 처음으로 마련한 고성능 컴퓨팅(High Performance Computing, 이하 HPC) 시스템 "Patriot"에 Hammerspace Data System이 데이터 계층으로 들어갔다는 소식입니다.

GPU 수량보다 눈여겨볼 대목은 따로 있습니다. 이 시스템의 스토리지는 전부 플래시로 짜지 않았습니다. 플래시와 하드디스크를 섞고, 그 위를 하나의 네임스페이스로 묶었습니다. 이번 글에서는 Patriot이 어떤 구성으로 만들어졌는지, 그리고 데이터 계층 설계에서 어떤 점을 참고할 만한지 정리해 보겠습니다.

## Patriot은 어떤 시스템인가

Patriot은 미 육군 전투능력개발사령부(Combat Capabilities Development Command, 이하 DEVCOM) 산하 육군연구소의 슈퍼컴퓨팅 자원 센터(DEVCOM U.S. Army Research Laboratory’s Supercomputing Resource Center, 이하 ARL DSRC)에 구축되었습니다. DoW는 HPC 현대화 프로그램(High Performance Computing Modernization Program, 이하 HPCMP)을 통해 과학자와 엔지니어에게 첨단 컴퓨팅 자원을 제공해 왔는데, Patriot은 여기에 SI와 ML 전용 환경을 더한 시스템입니다.

Hammerspace는 이 시스템을 "SI 팩토리(SI Factory)"라고 부릅니다. 가장 까다로운 SI 워크로드와 시뮬레이션 워크로드를 대상으로 하며, GPU 컴퓨팅, SI·시뮬레이션 소프트웨어 생태계, 고속 네트워크, 고성능 스토리지를 한 묶음으로 제공합니다.

## 네 회사의 기술이 한 시스템으로

Patriot은 컴퓨팅, 네트워크, 데이터 인프라, 전력·냉각을 네 회사가 나누어 맡은 구성입니다.

| 영역 | 담당 | 주요 구성 |
| --- | --- | --- |
| 가속 컴퓨팅 | NVIDIA | NVIDIA Hopper GPU 160개, NVIDIA RTX PRO 6000 GPU 48개, NVIDIA AI Enterprise, NVIDIA Base Command, NVIDIA Omniverse 라이브러리 |
| 서버·네트워크 | Cisco | NVIDIA GPU 가속 Cisco UCS 서버, Cisco Nexus One 아키텍처, GPU 간 통신용 800G 스파인-리프 패브릭, 프런트엔드와 스토리지를 함께 쓰는 400G 통합 네트워크 |
| 데이터 계층 | Hammerspace | 글로벌 네임스페이스와 자동 데이터 오케스트레이션을 갖춘 고성능 병렬 파일 시스템 |
| 전력·냉각 | Vertiv | 고밀도 SI 인프라용 전력과 냉각 |

GPU 간 통신망(800G)과 스토리지·프런트엔드망(400G)을 나눈 점이 눈에 띕니다. 학습 중 GPU끼리 주고받는 트래픽과, 데이터를 읽고 쓰는 트래픽이 서로 방해하지 않도록 한 설계로 보입니다.

## 올플래시 없이 만든 고성능 데이터 패브릭

이번 발표에서 특히 눈여겨볼 부분은 스토리지 비용입니다.

Patriot의 운영 환경과 별도의 테스트·개발 환경은 모두 Hammerspace의 병렬 파일 시스템을 씁니다. 이 파일 시스템은 네트워크 파일 시스템(Network File System, 이하 NFS)의 표준 병렬 확장인 병렬 NFS(parallel NFS, 이하 pNFS)를 기반으로 하고, Cisco UCS 스토리지 서버 위에서 동작합니다. 저장 매체 구성은 **NVMe(Non-Volatile Memory Express) 플래시 약 20%, 하드디스크(Hard Disk Drive, 이하 HDD) 80%**입니다.

플래시와 HDD가 섞여 있지만, 사용자 입장에서는 하나의 파일 시스템으로 보입니다. 원문이 소개하는 두 가지 장치 덕분입니다.

- **글로벌 네임스페이스:** 플래시와 HDD에 흩어진 데이터를 하나의 파일 시스템 경로로 보여 줍니다.
- **정책 기반 오케스트레이션:** 정책에 따라 데이터를 필요한 곳에 배치합니다. 예를 들어 지금 작업에 쓰는 데이터는 플래시에, 당장 쓰지 않는 데이터는 HDD에 두는 식으로 정책을 정할 수 있습니다.

이렇게 해서 전체 데이터를 플래시에 올리는 비용을 피한 것이 이번 구성의 요점입니다. 보관하는 데이터가 당장 쓰는 데이터보다 훨씬 많은 환경이라면, 올플래시와의 비용 차이는 더 커질 수 있습니다.

## 또 하나의 사일로를 만들지 않는 설계

Patriot은 단독 프로젝트가 아닙니다. HPCMP는 Hammerspace를 이용해 여러 슈퍼컴퓨팅 환경 전체에 걸친 데이터 패브릭을 구축하는 더 큰 계획을 갖고 있고, Patriot은 그 일부입니다.

새 AI 시스템을 들이면 보통 그 시스템 전용 스토리지가 함께 생기고, 기존 데이터를 그쪽으로 복사하는 작업이 반복됩니다. HPCMP는 반대로 새 SI 자원을 **기존 데이터에 연결하는** 방식을 택했습니다. 데이터 사일로를 하나 더 만드는 대신, 이미 있는 데이터를 새 자원에서도 그대로 쓰게 한 것입니다. Hammerspace는 이를 DoW 전반으로 SI를 확대하기 위한 기반이라고 설명합니다.

## 국내 AI 인프라 도입에 주는 시사점

이번 사례는 국방이라는 특수한 환경이지만, 국내에서 GPU 클러스터를 검토하는 기관과 기업에도 참고할 점이 있습니다.

- **스토리지 비용 구조를 먼저 따져 볼 만합니다.** GPU 예산이 커질수록 스토리지는 올플래시로 맞추고 싶어지지만, 실제로 자주 쓰는 데이터의 비율을 따져 보면 플래시와 HDD를 섞는 구성이 현실적인 선택지가 될 수 있습니다.
- **표준 프로토콜 기반이라는 점이 중요합니다.** pNFS는 리눅스 표준 NFS 클라이언트로 접근할 수 있어, 별도 전용 클라이언트를 설치·관리하는 부담을 줄입니다.
- **새 시스템을 기존 데이터와 어떻게 이을지 처음부터 설계해야 합니다.** 전용 스토리지를 하나 더 들이는 방식은 처음에는 간단하지만, 시스템이 늘어날수록 데이터 복사와 관리 비용이 쌓입니다.

## 마치며

Patriot 사례의 핵심은 GPU 규모가 아니라 데이터 계층의 설계입니다. 플래시와 HDD를 섞어 비용을 낮추고, 글로벌 네임스페이스와 정책 기반 오케스트레이션으로 성능이 필요한 곳에 데이터를 두며, 새 시스템을 기존 데이터에 연결해 사일로를 만들지 않았습니다.

AI·HPC 인프라를 새로 구축하거나 확장하면서 스토리지 비용과 데이터 이동 문제를 고민하고 계시다면, 이프리키아테크놀로지가 Hammerspace 공식 파트너로서 현재 환경에 맞는 구성을 함께 검토해 드리겠습니다.

## 참고

- [Hammerspace Powers First Super Intelligence Factory for U.S. Department of War High Performance Computing Modernization Program](https://hammerspace.com/hammerspace-powers-first-super-intelligence-factory-for-department-of-war/) (Hammerspace 보도자료, 2026-12-01)

## 주석

- **슈퍼 인텔리전스(Super Intelligence, SI):** 보도자료에서 쓴 표현으로, 원문에 별도 정의는 없습니다. 이 글에서는 원문 표기를 그대로 따랐습니다.
- **스파인-리프(Spine-and-Leaf):** 서버가 연결된 리프 스위치들을 상위 스파인 스위치가 모두 잇는 2계층 네트워크 구조입니다. 서로 다른 리프에 연결된 서버 사이는 항상 리프-스파인-리프의 같은 홉 수로 이어져 지연을 예측하기 쉽고, 스파인을 늘려 대역폭을 넓히기 쉬워 대규모 클러스터에 많이 쓰입니다.
- **pNFS(parallel NFS):** NFS 4.1 표준에 포함된 병렬 접근 기능입니다. 클라이언트가 메타데이터 서버를 거쳐 데이터 위치를 확인한 뒤, 여러 스토리지 노드에서 동시에 데이터를 읽고 씁니다.
- **글로벌 네임스페이스(Global Namespace):** 여러 위치와 장치에 흩어진 스토리지를 사용자에게 하나의 파일 시스템 경로로 보여 주는 구조입니다.
- **데이터 사일로(Data Silo):** 특정 시스템이나 부서에 갇혀 다른 곳에서 쉽게 쓰지 못하는 데이터 저장소를 말합니다.
