// 교육용 축약 fixture: 컴파일/실행 대상이 아님. SAFE_CONTROL
class Example {
  void demo() throws Exception {
    String password = System.getenv("DB_PASSWORD");
    connect(password);
  }
}
