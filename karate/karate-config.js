function fn() {
  var env = karate.env || 'local';
  var config = {
    baseUrl: java.lang.System.getProperty('BASE_URL') || 'http://localhost:8080',
    authToken: java.lang.System.getProperty('AUTH_TOKEN') || '',
    userToken: java.lang.System.getProperty('USER_TOKEN') || '',
    adminToken: java.lang.System.getProperty('ADMIN_TOKEN') || ''
  };

  if (env === 'staging') {
    config.baseUrl = config.baseUrl || 'https://staging.api.example.com';
  } else if (env === 'production') {
    config.baseUrl = config.baseUrl || 'https://api.example.com';
  }

  karate.configure('connectTimeout', 10000);
  karate.configure('readTimeout', 10000);
  karate.configure('headers', {
    'Content-Type': 'application/json',
    'Accept': 'application/json'
  });

  return config;
}
