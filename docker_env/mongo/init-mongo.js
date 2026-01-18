db = db.getSiblingDB('nuomi'); // 切换到要创建的数据库

db.createUser({
  user: 'nuomi',
  pwd: '123456',
  roles: ["readWrite", "dbAdmin"]
});