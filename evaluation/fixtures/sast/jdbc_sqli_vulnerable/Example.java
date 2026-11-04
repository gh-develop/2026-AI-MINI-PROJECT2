// 교육용 축약 fixture: 컴파일/실행 대상이 아님. JDBC_UNSAFE_SQL
class Example {
  void demo() throws Exception {
    statement.executeQuery("SELECT * FROM users WHERE name = '" + request.getParameter("name"));
  }
}
