// Golden-render harness: the NDK's AndroidBitmap API on the host, for Bitmaps that live in Java
// (Robolectric). lockPixels copies the Bitmap into native RGBA_8888 memory, laid out as on
// Android (bytes R, G, B, A; stride = width * 4); unlockPixels writes it back with setPixels.
// Nested locks of the same Bitmap share one buffer; the last unlock writes it back.
#include <android/bitmap.h>

#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <mutex>
#include <vector>

namespace {
struct Locked {
    jobject ref;
    uint32_t width, height;
    uint32_t* pixels;
    int count;
};
std::mutex gLock;
std::vector<Locked> gLocked;

bool describe(JNIEnv* env, jobject bitmap, uint32_t* width, uint32_t* height, bool* argb8888) {
    if (env == nullptr || bitmap == nullptr) return false;
    jclass cls = env->GetObjectClass(bitmap);
    jmethodID getWidth = env->GetMethodID(cls, "getWidth", "()I");
    jmethodID getHeight = env->GetMethodID(cls, "getHeight", "()I");
    jmethodID getConfig = env->GetMethodID(cls, "getConfig", "()Landroid/graphics/Bitmap$Config;");
    if (!getWidth || !getHeight || !getConfig) return false;
    jint w = env->CallIntMethod(bitmap, getWidth), h = env->CallIntMethod(bitmap, getHeight);
    jobject config = env->CallObjectMethod(bitmap, getConfig);
    if (env->ExceptionCheck() || w <= 0 || h <= 0 || config == nullptr) return false;
    jclass enumClass = env->FindClass("java/lang/Enum");
    jmethodID name = env->GetMethodID(enumClass, "name", "()Ljava/lang/String;");
    jstring configName = static_cast<jstring>(env->CallObjectMethod(config, name));
    const char* chars = env->GetStringUTFChars(configName, nullptr);
    *argb8888 = chars != nullptr && std::strcmp(chars, "ARGB_8888") == 0;
    if (chars != nullptr) env->ReleaseStringUTFChars(configName, chars);
    *width = static_cast<uint32_t>(w);
    *height = static_cast<uint32_t>(h);
    return !env->ExceptionCheck();
}

bool transfer(JNIEnv* env, jobject bitmap, uint32_t w, uint32_t h, uint32_t* pixels, bool toNative) {
    jclass cls = env->GetObjectClass(bitmap);
    jmethodID method = env->GetMethodID(cls, toNative ? "getPixels" : "setPixels", "([IIIIIII)V");
    if (!method) return false;
    const jsize n = static_cast<jsize>(w) * static_cast<jsize>(h);
    jintArray array = env->NewIntArray(n);
    if (array == nullptr) return false;
    std::vector<jint> argb(static_cast<size_t>(n));
    if (toNative) {
        env->CallVoidMethod(bitmap, method, array, 0, static_cast<jint>(w), 0, 0, static_cast<jint>(w), static_cast<jint>(h));
        env->GetIntArrayRegion(array, 0, n, argb.data());
        for (jsize i = 0; i < n; i++) {
            const uint32_t v = static_cast<uint32_t>(argb[i]);   // 0xAARRGGBB
            pixels[i] = (v & 0xff00ff00u) | ((v >> 16) & 0xffu) | ((v & 0xffu) << 16);   // bytes R,G,B,A
        }
    } else {
        for (jsize i = 0; i < n; i++) {
            const uint32_t v = pixels[i];
            argb[i] = static_cast<jint>((v & 0xff00ff00u) | ((v >> 16) & 0xffu) | ((v & 0xffu) << 16));
        }
        env->SetIntArrayRegion(array, 0, n, argb.data());
        env->CallVoidMethod(bitmap, method, array, 0, static_cast<jint>(w), 0, 0, static_cast<jint>(w), static_cast<jint>(h));
    }
    env->DeleteLocalRef(array);
    return !env->ExceptionCheck();
}
}  // namespace

extern "C" int AndroidBitmap_getInfo(JNIEnv* env, jobject bitmap, AndroidBitmapInfo* info) {
    uint32_t w = 0, h = 0;
    bool argb8888 = false;
    if (info == nullptr || !describe(env, bitmap, &w, &h, &argb8888)) return ANDROID_BITMAP_RESULT_JNI_EXCEPTION;
    info->width = w;
    info->height = h;
    info->stride = w * 4u;
    info->format = argb8888 ? ANDROID_BITMAP_FORMAT_RGBA_8888 : ANDROID_BITMAP_FORMAT_NONE;
    info->flags = 0;
    return ANDROID_BITMAP_RESULT_SUCCESS;
}

extern "C" int AndroidBitmap_lockPixels(JNIEnv* env, jobject bitmap, void** addr) {
    if (addr == nullptr) return ANDROID_BITMAP_RESULT_BAD_PARAMETER;
    std::lock_guard<std::mutex> guard(gLock);
    for (Locked& l : gLocked) {
        if (env->IsSameObject(l.ref, bitmap)) {
            l.count++;
            *addr = l.pixels;
            return ANDROID_BITMAP_RESULT_SUCCESS;
        }
    }
    uint32_t w = 0, h = 0;
    bool argb8888 = false;
    if (!describe(env, bitmap, &w, &h, &argb8888) || !argb8888) return ANDROID_BITMAP_RESULT_JNI_EXCEPTION;
    uint32_t* pixels = static_cast<uint32_t*>(std::malloc(static_cast<size_t>(w) * h * 4u));
    if (pixels == nullptr) return ANDROID_BITMAP_RESULT_ALLOCATION_FAILED;
    if (!transfer(env, bitmap, w, h, pixels, true)) {
        std::free(pixels);
        return ANDROID_BITMAP_RESULT_JNI_EXCEPTION;
    }
    gLocked.push_back({env->NewGlobalRef(bitmap), w, h, pixels, 1});
    *addr = pixels;
    return ANDROID_BITMAP_RESULT_SUCCESS;
}

extern "C" int AndroidBitmap_unlockPixels(JNIEnv* env, jobject bitmap) {
    std::lock_guard<std::mutex> guard(gLock);
    for (size_t i = 0; i < gLocked.size(); i++) {
        Locked& l = gLocked[i];
        if (!env->IsSameObject(l.ref, bitmap)) continue;
        if (--l.count > 0) return ANDROID_BITMAP_RESULT_SUCCESS;
        const bool ok = transfer(env, bitmap, l.width, l.height, l.pixels, false);
        std::free(l.pixels);
        env->DeleteGlobalRef(l.ref);
        gLocked.erase(gLocked.begin() + static_cast<long>(i));
        return ok ? ANDROID_BITMAP_RESULT_SUCCESS : ANDROID_BITMAP_RESULT_JNI_EXCEPTION;
    }
    return ANDROID_BITMAP_RESULT_BAD_PARAMETER;
}
