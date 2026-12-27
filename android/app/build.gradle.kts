plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
    id("org.jetbrains.kotlin.plugin.compose")
}

// A letra e as licenças são os mesmos do aplicativo do computador.
val pecas by tasks.registering(Sync::class) {
    from("../../fontes") { exclude("computador") }
    from("../../LICENSE")
    from("../../recursos") { include("LICENCA-icones-Lucide.txt", "LICENCA-Compose-Apache-2.0.txt") }
    into(layout.buildDirectory.dir("pecas"))
}

val versao = Regex("const val VERSAO = \"([^\"]+)\"").find(file("../nucleo/src/main/kotlin/mg/nucleo/Listas.kt").readText())!!.groupValues[1]

android {
    namespace = "mg"
    compileSdk = 35
    defaultConfig {
        // O mesmo endereço e a mesma chave da versão anterior: instala por cima e encontra os jogos que já estão no aparelho. Nunca mude.
        applicationId = "io.github.m0rd3k4z.masterizandogames"
        // -Pteste: outro endereço e outro nome, para experimentar uma versão nova sem encostar na que já está no aparelho.
        val teste = project.hasProperty("teste")
        if (teste) applicationIdSuffix = ".teste"
        manifestPlaceholders["nome"] = if (teste) "MG 2.0 teste" else "Masterizando Games"
        minSdk = 29
        targetSdk = 35
        versionCode = versao.split(".").map { it.toInt() }.let { it[0] * 10_000 + it[1] * 100 + (it.getOrNull(2) ?: 0) }
        versionName = versao + (project.findProperty("sufixo") ?: "")
    }
    buildFeatures { buildConfig = true }
    buildTypes {
        release {
            isMinifyEnabled = true
            isShrinkResources = true
            proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"), "regras.pro")
        }
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    sourceSets["main"].assets.srcDir(layout.buildDirectory.dir("pecas"))
    dependenciesInfo { includeInApk = false }
    packaging { resources.excludes += "/META-INF/**.version" }
}

tasks.named("preBuild") { dependsOn(pecas) }

kotlin { jvmToolchain(17) }
composeCompiler { stabilityConfigurationFiles.add(project.layout.projectDirectory.file("estaveis.conf")) }

dependencies {
    implementation(project(":nucleo"))
    implementation(platform("androidx.compose:compose-bom:2025.06.01"))
    implementation("androidx.compose.foundation:foundation")
    implementation("androidx.activity:activity-compose:1.10.1")
    implementation("androidx.lifecycle:lifecycle-viewmodel-ktx:2.9.1")
}
