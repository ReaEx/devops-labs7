FROM maven:3.8.5-openjdk-17-slim AS build

WORKDIR /app

COPY pom.xml src ./
COPY src ./src

RUN mvn clean package -DskipTests

FROM eclipse-temurin:17.0.14_7-jre-jammy

WORKDIR /app

COPY --from=build /app/target/*.jar app.jar
# --from=build взять файл из стадии build

ENTRYPOINT ["java", "-jar", "app.jar"]
