FROM maven:3.8.5-openjdk-17-slim

WORKDIR /app

COPY pom.xml src ./
COPY src ./src

RUN mvn clean package -DskipTests
# -DskipTests  — тесты не запускать

RUN cp /app/target/*.jar app.jar

ENTRYPOINT ["java", "-jar", "app.jar"]
