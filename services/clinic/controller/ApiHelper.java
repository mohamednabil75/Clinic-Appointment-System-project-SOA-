package controller;

import java.io.IOException;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;

public class ApiHelper {

    private final HttpClient client = HttpClient.newHttpClient();

    public String postResponse(String endpoint, int port, String json)
            throws IOException, InterruptedException {
        if (!endpoint.startsWith("/")) {
             endpoint = "/" + endpoint;
        }
        HttpRequest apiRequest = HttpRequest.newBuilder()
                .uri(URI.create("http://localhost:" + port + endpoint))
                .header("Content-Type", "application/json")
                .POST(HttpRequest.BodyPublishers.ofString(json))
                .build();

        HttpResponse<String> apiResponse = client.send(
                apiRequest,
                HttpResponse.BodyHandlers.ofString()
        );

        return apiResponse.body();
    }

    public HttpResponse<String> getHttpResponse(String endpoint, int port)
            throws IOException, InterruptedException {
        if (!endpoint.startsWith("/")) {
            endpoint = "/" + endpoint;
        }

        HttpRequest apiRequest = HttpRequest.newBuilder()
                .uri(URI.create("http://localhost:" + port + endpoint))
                .header("Accept", "application/json")
                .GET()
                .build();

        return client.send(apiRequest, HttpResponse.BodyHandlers.ofString());
    }

    public HttpResponse<String> putHttpResponse(String endpoint, int port)
            throws IOException, InterruptedException {
        if (!endpoint.startsWith("/")) {
            endpoint = "/" + endpoint;
        }

        HttpRequest apiRequest = HttpRequest.newBuilder()
                .uri(URI.create("http://localhost:" + port + endpoint))
                .header("Accept", "application/json")
                .PUT(HttpRequest.BodyPublishers.noBody())
                .build();

        return client.send(apiRequest, HttpResponse.BodyHandlers.ofString());
    }

    public String getResponse(String endpoint, int port)
            throws IOException, InterruptedException {

        return getHttpResponse(endpoint, port).body();
    }
}