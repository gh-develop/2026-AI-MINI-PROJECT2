// 교육용 축약 fixture: 컴파일/실행 대상이 아님. SSRF_UNTRUSTED_URL
class Example {
  void demo() throws Exception {
    new URL(request.getParameter("url")).openConnection();
  }
}
