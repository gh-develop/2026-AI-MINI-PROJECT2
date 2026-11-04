// 교육용 축약 fixture: 컴파일/실행 대상이 아님. PATH_UNCHECKED
class Example {
  void demo() throws Exception {
    Files.readString(Path.of("/srv/data", request.getParameter("file")));
  }
}
