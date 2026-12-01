package com.preditrade.ai

import android.Manifest
import android.annotation.SuppressLint
import android.content.Intent
import android.content.pm.PackageManager
import android.graphics.Color
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.webkit.CookieManager
import android.webkit.WebChromeClient
import android.webkit.WebResourceRequest
import android.webkit.WebView
import android.webkit.WebViewClient
import androidx.activity.ComponentActivity
import androidx.activity.OnBackPressedCallback
import androidx.activity.result.contract.ActivityResultContracts
import androidx.core.content.ContextCompat
import androidx.core.view.ViewCompat
import androidx.core.view.WindowInsetsCompat
import com.google.firebase.messaging.FirebaseMessaging

/**
 * Affiche l'application web PrediTrade AI et transmet le jeton de notification
 * Firebase à la page (paramètre ?fcm_token=...), qui l'associe au compte connecté.
 */
class MainActivity : ComponentActivity() {

    private lateinit var webView: WebView
    private val hoteApp: String? by lazy { Uri.parse(BuildConfig.APP_URL).host }

    private val demandeNotifications =
        registerForActivityResult(ActivityResultContracts.RequestPermission()) { }

    @SuppressLint("SetJavaScriptEnabled")
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        PushService.creerCanal(this)

        webView = WebView(this).apply {
            setBackgroundColor(Color.parseColor("#0A0E13"))
            settings.javaScriptEnabled = true
            settings.domStorageEnabled = true
            settings.loadWithOverviewMode = true
            settings.useWideViewPort = true
            webChromeClient = WebChromeClient()
            webViewClient = object : WebViewClient() {
                override fun shouldOverrideUrlLoading(view: WebView, request: WebResourceRequest): Boolean {
                    // Les liens externes (paiement, sites partenaires) s'ouvrent dans le navigateur
                    if (request.url.host == hoteApp) return false
                    startActivity(Intent(Intent.ACTION_VIEW, request.url))
                    return true
                }
            }
        }
        CookieManager.getInstance().apply {
            setAcceptCookie(true)
            setAcceptThirdPartyCookies(webView, true)
        }
        setContentView(webView)

        // Android 15 affiche l'app sous la barre d'état et la barre de navigation :
        // on décale la page pour qu'elle reste dans la zone visible.
        ViewCompat.setOnApplyWindowInsetsListener(webView) { vue, insets ->
            val barres = insets.getInsets(
                WindowInsetsCompat.Type.systemBars() or WindowInsetsCompat.Type.displayCutout()
            )
            vue.setPadding(barres.left, barres.top, barres.right, barres.bottom)
            insets
        }

        onBackPressedDispatcher.addCallback(this, object : OnBackPressedCallback(true) {
            override fun handleOnBackPressed() {
                if (webView.canGoBack()) webView.goBack() else finish()
            }
        })

        demanderPermissionNotifications()

        if (savedInstanceState != null) {
            webView.restoreState(savedInstanceState)
        } else {
            FirebaseMessaging.getInstance().token.addOnCompleteListener { tache ->
                val jeton = if (tache.isSuccessful) tache.result else PushService.jetonEnregistre(this)
                webView.loadUrl(adresseAvecJeton(jeton))
            }
        }
    }

    private fun adresseAvecJeton(jeton: String?): String {
        val base = Uri.parse(BuildConfig.APP_URL)
        return if (jeton.isNullOrBlank()) base.toString()
        else base.buildUpon().appendQueryParameter("fcm_token", jeton).build().toString()
    }

    private fun demanderPermissionNotifications() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU &&
            ContextCompat.checkSelfPermission(this, Manifest.permission.POST_NOTIFICATIONS)
            != PackageManager.PERMISSION_GRANTED
        ) {
            demandeNotifications.launch(Manifest.permission.POST_NOTIFICATIONS)
        }
    }

    override fun onSaveInstanceState(outState: Bundle) {
        super.onSaveInstanceState(outState)
        webView.saveState(outState)
    }

    override fun onPause() {
        super.onPause()
        CookieManager.getInstance().flush()
    }
}
