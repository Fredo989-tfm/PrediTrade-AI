package com.preditrade.ai

import android.Manifest
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Build
import androidx.core.app.NotificationCompat
import androidx.core.app.NotificationManagerCompat
import androidx.core.content.ContextCompat
import com.google.firebase.messaging.FirebaseMessagingService
import com.google.firebase.messaging.RemoteMessage

/**
 * Reçoit les notifications Firebase. Quand l'application est fermée, Android
 * les affiche lui-même ; quand elle est ouverte, on les affiche ici.
 */
class PushService : FirebaseMessagingService() {

    override fun onNewToken(token: String) {
        // Le nouveau jeton est transmis au serveur à la prochaine ouverture de l'application
        getSharedPreferences(PREFS, MODE_PRIVATE).edit().putString(CLE_JETON, token).apply()
    }

    override fun onMessageReceived(message: RemoteMessage) {
        val titre = message.notification?.title ?: message.data["title"] ?: getString(R.string.app_name)
        val texte = message.notification?.body ?: message.data["body"] ?: return
        afficher(this, titre, texte)
    }

    companion object {
        private const val PREFS = "preditrade"
        private const val CLE_JETON = "fcm_token"

        fun jetonEnregistre(context: Context): String? =
            context.getSharedPreferences(PREFS, Context.MODE_PRIVATE).getString(CLE_JETON, null)

        fun creerCanal(context: Context) {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                val canal = NotificationChannel(
                    context.getString(R.string.canal_alertes),
                    context.getString(R.string.canal_alertes_nom),
                    NotificationManager.IMPORTANCE_HIGH
                ).apply { description = context.getString(R.string.canal_alertes_description) }
                context.getSystemService(NotificationManager::class.java).createNotificationChannel(canal)
            }
        }

        fun afficher(context: Context, titre: String, texte: String) {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU &&
                ContextCompat.checkSelfPermission(context, Manifest.permission.POST_NOTIFICATIONS)
                != PackageManager.PERMISSION_GRANTED
            ) return

            creerCanal(context)
            val ouvrir = PendingIntent.getActivity(
                context, 0,
                Intent(context, MainActivity::class.java).addFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP),
                PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
            )
            val notification = NotificationCompat.Builder(context, context.getString(R.string.canal_alertes))
                .setSmallIcon(R.drawable.ic_notification)
                .setColor(ContextCompat.getColor(context, R.color.accent))
                .setContentTitle(titre)
                .setContentText(texte)
                .setStyle(NotificationCompat.BigTextStyle().bigText(texte))
                .setPriority(NotificationCompat.PRIORITY_HIGH)
                .setAutoCancel(true)
                .setContentIntent(ouvrir)
                .build()
            NotificationManagerCompat.from(context).notify(System.currentTimeMillis().toInt(), notification)
        }
    }
}
