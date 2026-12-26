plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
    id("org.jetbrains.kotlin.plugin.compose")
}

android {
    namespace = "mg"
    compileSdk = 35
    defaultConfig {
        // Endereço diferente do aplicativo de verdade: os dois ficam lado a lado, e um não vê os dados do outro.
        applicationId = "io.github.m0rd3k4z.masterizandogames.kotlin"
        minSdk = 29
        targetSdk = 35
        versionCode = 1
        versionName = "experiência 1"
    }
    buildTypes {
        release {
            isMinifyEnabled = true
            isShrinkResources = true
            proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"))
        }
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    sourceSets["main"].assets.srcDirs("../../fontes")
    dependenciesInfo { includeInApk = false }
}

kotlin { jvmToolchain(17) }

dependencies {
    implementation(platform("androidx.compose:compose-bom:2025.06.01"))
    implementation("androidx.compose.foundation:foundation")
    implementation("androidx.activity:activity-compose:1.10.1")
}
