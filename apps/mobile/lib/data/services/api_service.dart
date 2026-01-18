import 'package:dio/dio.dart';
import 'package:flutter/foundation.dart';

import '../../core/config/app_config.dart';
import '../../core/utils/app_logger.dart';

class ApiService {
  static ApiService? _instance;
  static Dio? _dio;

  ApiService._();

  static ApiService get instance {
    _instance ??= ApiService._();
    return _instance!;
  }

  static Dio get dio {
    if (_dio == null) {
      _dio = Dio();
      _setupInterceptors();
    }
    return _dio!;
  }

  static void _setupInterceptors() {
    dio.options.baseUrl = '${AppConfig.baseUrl}/${AppConfig.apiVersion}';
    dio.options.connectTimeout = AppConfig.apiTimeout;
    dio.options.receiveTimeout = AppConfig.apiTimeout;
    dio.options.sendTimeout = AppConfig.apiTimeout;

    // Request/Response logging interceptor
    if (kDebugMode) {
      dio.interceptors.add(
        LogInterceptor(
          requestHeader: true,
          requestBody: true,
          responseHeader: true,
          responseBody: true,
          logPrint: (object) => AppLogger.debug('API: $object'),
        ),
      );
    }

    // Auth interceptor
    dio.interceptors.add(
      InterceptorsWrapper(
        onRequest: (options, handler) {
          final token = AppConfig.authToken;
          if (token != null) {
            options.headers['Authorization'] = 'Bearer $token';
          }
          options.headers['Content-Type'] = 'application/json';
          options.headers['Accept'] = 'application/json';
          handler.next(options);
        },
        onResponse: (response, handler) {
          AppLogger.info(
            'API Response: ${response.statusCode} - ${response.requestOptions.path}',
          );
          handler.next(response);
        },
        onError: (error, handler) async {
          AppLogger.error(
            'API Error: ${error.response?.statusCode} - ${error.requestOptions.path}',
            error,
          );

          // Handle 401 unauthorized - refresh token or logout
          if (error.response?.statusCode == 401) {
            final refreshed = await _tryRefreshToken();
            if (refreshed) {
              // Retry the original request
              final options = error.requestOptions;
              options.headers['Authorization'] =
                  'Bearer ${AppConfig.authToken}';

              try {
                final response = await dio.fetch(options);
                handler.resolve(response);
                return;
              } catch (e) {
                AppLogger.error('Retry after token refresh failed', e);
              }
            } else {
              // Force logout - token refresh failed
              AppConfig.clearUserData();
              // TODO: Navigate to login screen
            }
          }

          handler.next(error);
        },
      ),
    );

    // Retry interceptor for network errors
    dio.interceptors.add(
      InterceptorsWrapper(
        onError: (error, handler) async {
          if (_shouldRetry(error)) {
            try {
              AppLogger.warning(
                'Retrying request: ${error.requestOptions.path}',
              );
              final response = await dio.fetch(error.requestOptions);
              handler.resolve(response);
              return;
            } catch (retryError) {
              AppLogger.error('Retry failed', retryError);
            }
          }
          handler.next(error);
        },
      ),
    );
  }

  static bool _shouldRetry(DioException error) {
    // Retry on network errors, timeouts, and 500+ server errors
    return error.type == DioExceptionType.connectionTimeout ||
        error.type == DioExceptionType.receiveTimeout ||
        error.type == DioExceptionType.connectionError ||
        (error.response != null && error.response!.statusCode! >= 500);
  }

  static Future<bool> _tryRefreshToken() async {
    final refreshToken = AppConfig.refreshToken;
    if (refreshToken == null) {
      AppLogger.warning('No refresh token available');
      return false;
    }

    try {
      final response = await Dio().post(
        '${AppConfig.baseUrl}/${AppConfig.apiVersion}/auth/refresh',
        data: {'refresh_token': refreshToken},
      );

      if (response.statusCode == 200) {
        final data = response.data;
        AppConfig.authToken = data['access_token'];
        AppConfig.refreshToken = data['refresh_token'];
        AppLogger.info('Token refreshed successfully');
        return true;
      }
    } catch (e) {
      AppLogger.error('Token refresh failed', e);
    }

    return false;
  }

  // Generic GET request
  Future<Response<T>> get<T>(
    String path, {
    Map<String, dynamic>? queryParameters,
    Options? options,
    CancelToken? cancelToken,
  }) async {
    try {
      debugPrint('🌐 API GET: $path');
      debugPrint('🔍 Query params: $queryParameters');
      debugPrint('🔗 Full URL: ${dio.options.baseUrl}$path');

      final response = await dio.get<T>(
        path,
        queryParameters: queryParameters,
        options: options,
        cancelToken: cancelToken,
      );

      debugPrint('✅ Response status: ${response.statusCode}');
      debugPrint('📥 Response data type: ${response.data.runtimeType}');

      return response;
    } catch (e) {
      AppLogger.error('GET request failed: $path', e);
      debugPrint('❌ GET error: $e');
      rethrow;
    }
  }

  // Generic POST request
  Future<Response<T>> post<T>(
    String path, {
    dynamic data,
    Map<String, dynamic>? queryParameters,
    Options? options,
    CancelToken? cancelToken,
  }) async {
    try {
      final response = await dio.post<T>(
        path,
        data: data,
        queryParameters: queryParameters,
        options: options,
        cancelToken: cancelToken,
      );
      return response;
    } catch (e) {
      AppLogger.error('POST request failed: $path', e);
      rethrow;
    }
  }

  // Generic PUT request
  Future<Response<T>> put<T>(
    String path, {
    dynamic data,
    Map<String, dynamic>? queryParameters,
    Options? options,
    CancelToken? cancelToken,
  }) async {
    try {
      final response = await dio.put<T>(
        path,
        data: data,
        queryParameters: queryParameters,
        options: options,
        cancelToken: cancelToken,
      );
      return response;
    } catch (e) {
      AppLogger.error('PUT request failed: $path', e);
      rethrow;
    }
  }

  // Generic PATCH request
  Future<Response<T>> patch<T>(
    String path, {
    dynamic data,
    Map<String, dynamic>? queryParameters,
    Options? options,
    CancelToken? cancelToken,
  }) async {
    try {
      final response = await dio.patch<T>(
        path,
        data: data,
        queryParameters: queryParameters,
        options: options,
        cancelToken: cancelToken,
      );
      return response;
    } catch (e) {
      AppLogger.error('PATCH request failed: $path', e);
      rethrow;
    }
  }

  // Generic DELETE request
  Future<Response<T>> delete<T>(
    String path, {
    dynamic data,
    Map<String, dynamic>? queryParameters,
    Options? options,
    CancelToken? cancelToken,
  }) async {
    try {
      final response = await dio.delete<T>(
        path,
        data: data,
        queryParameters: queryParameters,
        options: options,
        cancelToken: cancelToken,
      );
      return response;
    } catch (e) {
      AppLogger.error('DELETE request failed: $path', e);
      rethrow;
    }
  }

  // Upload file
  Future<Response> uploadFile(
    String path,
    String filePath, {
    String fieldName = 'file',
    Map<String, dynamic>? data,
    ProgressCallback? onSendProgress,
  }) async {
    try {
      final formData = FormData.fromMap({
        fieldName: await MultipartFile.fromFile(filePath),
        if (data != null) ...data,
      });

      final response = await dio.post(
        path,
        data: formData,
        onSendProgress: onSendProgress,
      );

      return response;
    } catch (e) {
      AppLogger.error('File upload failed: $path', e);
      rethrow;
    }
  }

  // Handle API errors consistently
  static String getErrorMessage(dynamic error) {
    if (error is DioException) {
      switch (error.type) {
        case DioExceptionType.connectionTimeout:
        case DioExceptionType.receiveTimeout:
        case DioExceptionType.sendTimeout:
          return 'La conexión ha expirado. Intenta de nuevo.';

        case DioExceptionType.connectionError:
          return 'Error de conexión. Verifica tu internet.';

        case DioExceptionType.badResponse:
          final statusCode = error.response?.statusCode;
          final message =
              error.response?.data?['message'] ?? error.response?.statusMessage;

          switch (statusCode) {
            case 400:
              return message ?? 'Solicitud inválida.';
            case 401:
              return 'Sesión expirada. Inicia sesión nuevamente.';
            case 403:
              return 'No tienes permisos para realizar esta acción.';
            case 404:
              return 'Recurso no encontrado.';
            case 422:
              return message ?? 'Datos inválidos.';
            case 500:
            case 502:
            case 503:
            case 504:
              return 'Error del servidor. Intenta más tarde.';
            default:
              return message ?? 'Ha ocurrido un error inesperado.';
          }

        default:
          return error.message ?? 'Ha ocurrido un error inesperado.';
      }
    }

    return 'Ha ocurrido un error inesperado.';
  }
}
