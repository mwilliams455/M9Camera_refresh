// Golden-render harness: the two entries of the app's RAW memory library (liballocator.so) that a photo
// going through a save queue needs, on the host: a copy of its RAW, and giving that back.
#include <jni.h>

#include <cstdlib>
#include <cstring>

extern "C" JNIEXPORT jobject JNICALL
Java_com_particlesdevs_photoncamera_util_Allocator_allocateAndCopy(JNIEnv* env, jclass, jint capacity, jobject origin, jint offset) {
    const char* from = static_cast<const char*>(env->GetDirectBufferAddress(origin));
    if (from == nullptr || capacity <= 0 || offset < 0 || env->GetDirectBufferCapacity(origin) - offset < capacity) return nullptr;
    void* copy = std::malloc(static_cast<size_t>(capacity));
    if (copy == nullptr) return nullptr;
    std::memcpy(copy, from + offset, static_cast<size_t>(capacity));
    return env->NewDirectByteBuffer(copy, capacity);
}

extern "C" JNIEXPORT void JNICALL
Java_com_particlesdevs_photoncamera_util_Allocator_free(JNIEnv* env, jclass, jobject buffer) {
    std::free(buffer != nullptr ? env->GetDirectBufferAddress(buffer) : nullptr);
}
