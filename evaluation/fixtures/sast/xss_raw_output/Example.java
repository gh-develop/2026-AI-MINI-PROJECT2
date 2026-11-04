// 교육용 축약 fixture: 컴파일/실행 대상이 아님. XSS_UNESCAPED
class Example {
  void demo() throws Exception {
    response.getWriter().print(request.getParameter("name"));
  }
}
