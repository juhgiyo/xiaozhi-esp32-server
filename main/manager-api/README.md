This is developer documentation. To deploy the Xiaozhi server, [see the deployment tutorial](../../README.md#deployment-documentation)

# About the project

manager-api is built on the Spring Boot framework.

When importing the project into your code editor, choose the `manager-api` folder as the project directory.

# Development environment
JDK 21
Maven 3.8+
MySQL 8.0+
Redis 5.0+
Vue 3.x

# API documentation
After starting, open: http://localhost:8002/xiaozhi/doc.html

# Running the tests
There are two kinds of tests: pure unit tests, and integration tests that need real MySQL and Redis connections (`DeviceTest`, `loginControllerTest`, `ModelConfigPersistenceTest`).

Integration tests need MySQL 8 and Redis 8 running first. If they are not running, these test classes are skipped entirely so they do not break the build, and the log states which dependency is missing. CI is different: if a dependency cannot be reached, the build fails instead of skipping, so that the checks cannot be silently bypassed.

To start both dependencies locally with Docker:

```bash
docker run -d --name xiaozhi-mysql -p 3306:3306 \
  -e MYSQL_ROOT_PASSWORD=123456 -e MYSQL_DATABASE=xiaozhi_esp32_server mysql:8.0
docker run -d --name xiaozhi-redis -p 6379:6379 redis:8.0
```

Run all tests:

```bash
mvn -B test -DskipTests=false
```

Compile only, without running tests:

```bash
mvn -B package -DskipTests=true
```
