// 교육용 축약 fixture: 컴파일/실행 대상이 아님. XXE_PARSER
class Example {
  void demo() throws Exception {
    DocumentBuilderFactory.newInstance().newDocumentBuilder().parse(request.getInputStream());
  }
}
