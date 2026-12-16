plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

android {
    namespace = "com.privatevault"
    compileSdk = 35
    defaultConfig {
        applicationId = "com.privatevault"
        minSdk = 30
        targetSdk = 35
        versionCode = 1
        versionName = "1.0"
    }
    // Release signing: the owner's own keystore, passed as Gradle properties (-P or ~/.gradle/gradle.properties)
    // or environment variables. Nothing is stored in the repository. Without them the release APK is unsigned.
    fun prop(n: String) = (findProperty(n) as String?) ?: System.getenv(n)
    val storePath = prop("VAULT_STORE_FILE")
    signingConfigs {
        if (storePath != null) create("release") {
            storeFile = file(storePath)
            storePassword = prop("VAULT_STORE_PASSWORD")
            keyAlias = prop("VAULT_KEY_ALIAS")
            keyPassword = prop("VAULT_KEY_PASSWORD") ?: prop("VAULT_STORE_PASSWORD")
            enableV2Signing = true
            enableV3Signing = true
        }
    }
    buildFeatures { buildConfig = true }
    buildTypes {
        release {
            isDebuggable = false
            isMinifyEnabled = true
            isShrinkResources = true
            signingConfig = signingConfigs.findByName("release")
            proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"))
        }
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions { jvmTarget = "17" }
}
// Android framework + Kotlin stdlib, plus exactly one library: ZXing core (pure Java, offline, no Play
// Services) to draw and read the QR vault code. It uses no reflection on the QR paths, so the default
// R8 rules are enough; R8 strips the other barcode formats.

dependencies {
    implementation("com.google.zxing:core:3.5.3")
    testImplementation("junit:junit:4.13.2")
}
