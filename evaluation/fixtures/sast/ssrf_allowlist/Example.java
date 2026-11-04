// 교육용 축약 fixture: 컴파일/실행 대상이 아님. SAFE_CONTROL
class Example {
  void demo() throws Exception {
    Map<String, String> allowed = Map.of("status", "https://status.example.com/health");
    String target = allowed.get(request.getParameter("service"));
    if (target == null) throw new SecurityException();
    new URL(target).openConnection();
  }
}
