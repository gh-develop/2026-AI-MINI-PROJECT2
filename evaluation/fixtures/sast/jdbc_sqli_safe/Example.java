// 교육용 축약 fixture: 컴파일/실행 대상이 아님. SAFE_CONTROL
class Example {
  void demo() throws Exception {
    PreparedStatement statement = connection.prepareStatement("SELECT * FROM users WHERE name = ?");
    statement.setString(1, request.getParameter("name"));
    statement.executeQuery();
  }
}
